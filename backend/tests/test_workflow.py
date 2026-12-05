from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
import pytest
from fastapi import HTTPException
from docksuno.service import WorkflowService

OP = {"id": "operator", "role": "operator"}
SUP = {"id": "supervisor", "role": "supervisor"}


def draft(service, *, multi=True, received=98, damaged=5, delivery="SHIP-001"):
    r = service.create_receipt("4821" if multi else "4822", delivery, OP)
    patches = [{"line_id": "tea", "received": received, "damaged": damaged}, {"line_id": "biscuits", "received": 40, "damaged": 0}] if multi else [{"line_id": "rice", "received": 20, "damaged": 0}]
    return service.update_lines(r["id"], r["revision"], patches, OP)


def confirmed(service, r):
    r = service.prepare_readback(r["id"], r["revision"], OP)
    r = service.complete_readback(r["id"], r["revision"], r["readback"]["token"], OP)
    return service.confirm(r["id"], r["revision"], r["readback"]["token"], OP)


def approved(service, r):
    r = confirmed(service, r)
    if r["status"] == "awaiting_approval":
        r = service.approve(r["id"], r["revision"], SUP)
    return r


def assert_error(status, fn, *args):
    with pytest.raises(HTTPException) as exc:
        fn(*args)
    assert exc.value.status_code == status


def test_correction_full_flow_and_duplicate(service):
    r = draft(service)
    old_revision = r["revision"]
    r = service.update_lines(r["id"], r["revision"], [{"line_id": "tea", "received": 98, "damaged": 2}], OP)
    tea = next(l for l in r["lines"] if l["line_id"] == "tea")
    assert (tea["saleable"], tea["damaged"], tea["missing"]) == (96, 2, 2)
    assert next(l for l in r["lines"] if l["line_id"] == "biscuits")["saleable"] == 40
    assert_error(409, service.prepare_readback, r["id"], old_revision, OP)
    r = approved(service, r)
    result = service.commit(r["id"], r["revision"], "post-001", OP)
    retry = service.commit(r["id"], r["revision"], "post-001", OP)
    assert result["result"] == retry["result"]
    stocks = {s["sku"]: s for s in service.inventory()}
    assert stocks["TEA-100"]["saleable"] == 96
    assert stocks["TEA-100"]["quarantined"] == 2
    assert len(service.cases()) == 1
    assert len(list(service.col("movements").stream())) == 2
    old = service.col("revisions").document(f'{r["id"]}-{old_revision}').get().to_dict()
    assert old["lines"][0]["damaged"] == 5
    assert_error(409, service.commit, r["id"], r["revision"], "different-key", OP)


def test_correction_invalidates_approval_and_confirmation(service):
    r = approved(service, draft(service))
    rev = r["revision"]
    r = service.update_lines(r["id"], rev, [{"line_id": "tea", "received": 98, "damaged": 2}], OP)
    assert r["status"] == "draft"
    assert r["readback"] is None
    assert r["confirmed_revision"] is None and r["approved_revision"] is None
    assert_error(409, service.approve, r["id"], rev, SUP)
    assert_error(409, service.commit, r["id"], rev, "stale", OP)
    assert_error(409, service.commit, r["id"], r["revision"], "unconfirmed", OP)
    assert all(s["saleable"] == 0 for s in service.inventory())


def test_interrupted_readback_cannot_confirm(service):
    r = draft(service)
    r = service.prepare_readback(r["id"], r["revision"], OP)
    token, rev = r["readback"]["token"], r["revision"]
    assert_error(409, service.confirm, r["id"], rev, token, OP)
    r = service.interrupt(r["id"], rev, OP)
    assert_error(409, service.complete_readback, r["id"], rev, token, OP)
    assert_error(409, service.confirm, r["id"], r["revision"], token, OP)
    assert r["status"] == "draft"


def test_readback_replacement_invalidates_old_token(service):
    r = draft(service)
    old = service.prepare_readback(r["id"], r["revision"], OP)
    current = service.prepare_readback(r["id"], r["revision"], OP)
    assert current["readback"]["token"] != old["readback"]["token"]
    assert_error(409, service.complete_readback, r["id"], r["revision"], old["readback"]["token"], OP)


def test_supervisor_return_requires_new_confirmation(service):
    r = confirmed(service, draft(service))
    r = service.return_for_recount(r["id"], r["revision"], "Recount damaged cartons", SUP)
    assert r["status"] == "draft" and r["confirmed_revision"] is None
    assert r["audit"][-1]["action"] == "returned"
    assert service.cases() == []
    assert all(s["saleable"] == 0 for s in service.inventory())


def test_clean_receipt_skips_supervisor(service):
    r = confirmed(service, draft(service, multi=False))
    assert r["status"] == "confirmed"
    r = service.commit(r["id"], r["revision"], "clean", OP)
    assert r["result"]["case_id"] is None
    assert r["status"] == "committed"


@pytest.mark.parametrize("patch", [
    {"line_id": "tea", "received": -1, "damaged": 0},
    {"line_id": "tea", "received": 101, "damaged": 0},
    {"line_id": "tea", "received": 98, "damaged": 99},
    {"line_id": "tea", "received": 1.5, "damaged": 0},
    {"line_id": "tea", "received": True, "damaged": 0},
    {"line_id": "unknown", "received": 1, "damaged": 0},
])
def test_invalid_counts_do_not_change_receipt(service, patch):
    r = draft(service)
    assert_error(422, service.update_lines, r["id"], r["revision"], [patch], OP)
    assert service.get_receipt(r["id"]) == r


def test_partial_invalid_batch_is_rejected_atomically(service):
    r = draft(service)
    assert_error(422, service.update_lines, r["id"], r["revision"], [
        {"line_id": "tea", "received": 90, "damaged": 0},
        {"line_id": "biscuits", "received": 900, "damaged": 0},
    ], OP)
    assert service.get_receipt(r["id"]) == r


def test_uncounted_lines_block_readback(service):
    r = service.create_receipt("4821", "partial", OP)
    r = service.update_lines(r["id"], r["revision"], [{"line_id": "tea", "received": 100, "damaged": 0}], OP)
    assert_error(422, service.prepare_readback, r["id"], r["revision"], OP)


def test_operator_cannot_approve_or_reverse(service):
    r = confirmed(service, draft(service))
    assert_error(403, service.approve, r["id"], r["revision"], OP)
    assert_error(403, service.reverse, r["id"], r["revision"], "reason", "key", OP)
    assert_error(403, service.confirm, r["id"], r["revision"], "token", SUP)
    assert_error(409, service.commit, r["id"], r["revision"], "no-approval", OP)


def test_fault_between_staged_writes_rolls_back_everything(service):
    r = approved(service, draft(service))
    def fail():
        raise RuntimeError("Injected outage before Firestore commit")
    service.before_commit = fail
    with pytest.raises(RuntimeError, match="Injected outage"):
        service.commit(r["id"], r["revision"], "fault", OP)
    assert service.get_receipt(r["id"])["status"] == "approved"
    assert service.cases() == []
    assert list(service.col("movements").stream()) == []
    assert all(s["saleable"] == 0 for s in service.inventory())
    service.before_commit = None
    assert service.commit(r["id"], r["revision"], "fault", OP)["status"] == "committed"


def test_concurrent_duplicate_commit_posts_once(service):
    r = approved(service, draft(service))
    barrier = Barrier(4)
    def post(_):
        barrier.wait()
        return service.commit(r["id"], r["revision"], "same-key", OP)
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(post, range(4)))
    assert len({x["result"]["receipt_number"] for x in results}) == 1
    assert len(service.cases()) == 1
    assert len(list(service.col("movements").stream())) == 2
    assert next(s for s in service.inventory() if s["sku"] == "TEA-100")["saleable"] == 93


def test_concurrent_edit_and_commit_serializes_safely(service):
    r = approved(service, draft(service))
    barrier = Barrier(2)
    def action(which):
        barrier.wait()
        try:
            if which == "commit":
                return service.commit(r["id"], r["revision"], "race", OP)["status"]
            return service.update_lines(r["id"], r["revision"], [{"line_id": "tea", "received": 98, "damaged": 2}], OP)["status"]
        except HTTPException as exc:
            assert exc.status_code == 409
            return "conflict"
    with ThreadPoolExecutor(max_workers=2) as pool:
        result = list(pool.map(action, ["commit", "edit"]))
    assert result.count("conflict") == 1
    current = service.get_receipt(r["id"])
    if current["status"] == "committed":
        assert current["lines"][0]["damaged"] == 5
    else:
        assert current["status"] == "draft" and current["lines"][0]["damaged"] == 2
        assert service.cases() == []


def test_restart_preserves_ids_and_seed_does_not_reset_stock(service):
    r = approved(service, draft(service))
    result = service.commit(r["id"], r["revision"], "restart", OP)
    new_service = WorkflowService(service.config)
    try:
        new_service.seed()
        retry = new_service.commit(r["id"], r["revision"], "restart", OP)
        assert retry["result"] == result["result"]
        assert next(s for s in new_service.inventory() if s["sku"] == "TEA-100")["saleable"] == 93
    finally:
        new_service.db.close()


def test_delivery_identity_reused_safely_then_replaced_after_reversal(service):
    r = approved(service, draft(service, delivery="A/B"))
    duplicate = service.create_receipt("4821", "a/b", OP)
    assert duplicate["id"] == r["id"]
    r = service.commit(r["id"], r["revision"], "original", OP)
    assert_error(409, service.update_lines, r["id"], r["revision"], [{"line_id": "tea", "received": 98, "damaged": 2}], OP)
    r = service.reverse(r["id"], r["revision"], "Wrong delivery count", "reverse-once", SUP)
    assert r["status"] == "reversed"
    retry = service.reverse(r["id"], r["revision"], "Wrong delivery count", "reverse-once", SUP)
    assert retry["id"] == r["id"]
    assert all(s["saleable"] == 0 and s["quarantined"] == 0 for s in service.inventory())
    assert service.cases()[0]["status"] == "reversed"
    assert len(list(service.col("movements").stream())) == 4
    replacement = service.create_receipt("4821", "A/B", OP)
    assert replacement["id"] != r["id"] and replacement["status"] == "draft"


def test_concurrent_same_delivery_creation_returns_one_receipt(service):
    barrier = Barrier(3)
    def create(_):
        barrier.wait()
        return service.create_receipt("4821", "DUPLICATE-DELIVERY", OP)
    with ThreadPoolExecutor(max_workers=3) as pool:
        results = list(pool.map(create, range(3)))
    assert len({r["id"] for r in results}) == 1
    assert len(service.list_receipts()) == 1
    assert len(list(service.col("deliveries").stream())) == 1


def test_completed_old_readback_cannot_confirm_after_correction(service):
    r = draft(service)
    r = service.prepare_readback(r["id"], r["revision"], OP)
    r = service.complete_readback(r["id"], r["revision"], r["readback"]["token"], OP)
    token, revision = r["readback"]["token"], r["revision"]
    current = service.update_lines(r["id"], revision, [{"line_id": "tea", "received": 98, "damaged": 2}], OP)
    assert_error(409, service.confirm, r["id"], revision, token, OP)
    assert_error(409, service.confirm, r["id"], current["revision"], token, OP)
    assert service.get_receipt(r["id"])["confirmed_revision"] is None
