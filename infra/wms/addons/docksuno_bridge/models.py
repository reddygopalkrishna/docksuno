"""Atomic Odoo side of an explicitly non-atomic cross-system synchronization."""
import hashlib
import json
import re

from odoo import api, fields, models
from odoo.exceptions import AccessError, ValidationError


class ReceiptBridge(models.Model):
    _name = "docksuno.receipt.bridge"
    _description = "DockSuno synthetic warehouse receipt import"

    source_key = fields.Char(required=True, index=True)
    payload_hash = fields.Char(required=True)
    payload_json = fields.Text(required=True)
    picking_ids = fields.Many2many("stock.picking", "docksuno_bridge_pick_rel", "bridge_id", "picking_id")
    reversal_ids = fields.Many2many("stock.picking", "docksuno_bridge_reverse_rel", "bridge_id", "picking_id")
    state = fields.Selection([("posted", "Posted"), ("reversed", "Reversed")], required=True, default="posted")
    _sql_constraints = [("source_unique", "unique(source_key)", "Source receipt already imported")]

    def _authorize(self):
        if not self.env.user.has_group("stock.group_stock_manager"):
            raise AccessError("Inventory manager required for synthetic receipt synchronization")
        if self.env.cr.dbname != "docksuno_wms":
            raise AccessError("This bridge is restricted to the dedicated synthetic database")

    @api.model
    def _validate_payload(self, payload):
        if not isinstance(payload, dict) or set(payload) != {"source_key", "receipt_id", "revision", "delivery_id", "lines"}:
            raise ValidationError("Invalid receipt envelope")
        if not re.fullmatch(r"[a-f0-9]{32}", payload["receipt_id"]):
            raise ValidationError("Invalid source receipt ID")
        if type(payload["revision"]) is not int or payload["revision"] < 1:
            raise ValidationError("Invalid revision")
        if payload["source_key"] != f'docksuno:{payload["receipt_id"]}:{payload["revision"]}':
            raise ValidationError("Source identity does not match receipt revision")
        if not isinstance(payload["delivery_id"], str) or not payload["delivery_id"].startswith("WMS-SYNTH-"):
            raise ValidationError("Only explicitly synthetic WMS deliveries are accepted")
        if not isinstance(payload["lines"], list) or not 1 <= len(payload["lines"]) <= 50:
            raise ValidationError("Invalid receipt lines")
        seen = set()
        for line in payload["lines"]:
            if set(line) != {"sku", "received", "damaged", "saleable", "missing"} or line["sku"] not in {"TEA-100", "BIS-040", "RICE-020"} or line["sku"] in seen:
                raise ValidationError("Unknown or duplicate SKU")
            seen.add(line["sku"])
            if any(type(line[k]) is not int or not 0 <= line[k] <= 100000 for k in ("received", "damaged", "saleable", "missing")):
                raise ValidationError("Invalid integer counts")
            if line["saleable"] + line["damaged"] != line["received"]:
                raise ValidationError("Receipt counts do not reconcile")
        return json.dumps(payload, sort_keys=True, separators=(",", ":"))

    def _lock(self, key):
        # Serialize same-key imports before searching; PostgreSQL uniqueness is a second guard.
        number = int.from_bytes(hashlib.sha256(key.encode()).digest()[:8], "big", signed=True)
        self.env.cr.execute("SELECT pg_advisory_xact_lock(%s)", (number,))

    def _result(self):
        self.ensure_one()
        pickings, reversals = self.picking_ids.sorted("id"), self.reversal_ids.sorted("id")
        return {"source_key": self.source_key, "state": self.state, "picking_ids": pickings.ids,
                "picking_names": pickings.mapped("name"), "reversal_ids": reversals.ids,
                "reversal_names": reversals.mapped("name"), "payload_hash": self.payload_hash}

    def _locations(self):
        warehouse = self.env["stock.warehouse"].search([("company_id", "=", self.env.company.id)], limit=1)
        quarantine = self.env["stock.location"].search([("name", "=", "DockSuno Quarantine"), ("usage", "=", "internal")], limit=1)
        if not warehouse or not quarantine:
            raise ValidationError("Synthetic warehouse has not been initialized")
        return warehouse, self.env.ref("stock.stock_location_suppliers"), warehouse.lot_stock_id, quarantine

    def _transfer(self, payload, field, source, destination, picking_type):
        moves = []
        for line in payload["lines"]:
            if not line[field]:
                continue
            product = self.env["product.product"].search([("default_code", "=", line["sku"])], limit=1)
            if not product or not product.is_storable:
                raise ValidationError("Synthetic SKU mapping missing")
            moves.append((0, 0, {"name": product.name, "product_id": product.id,
                "product_uom_qty": line[field], "product_uom": product.uom_id.id,
                "location_id": source.id, "location_dest_id": destination.id}))
        if not moves:
            return self.env["stock.picking"]
        picking = self.env["stock.picking"].create({"picking_type_id": picking_type.id,
            "location_id": source.id, "location_dest_id": destination.id,
            "origin": payload["source_key"], "move_ids_without_package": moves})
        picking.action_confirm()
        picking.action_assign()
        for move in picking.move_ids:
            move.write({"quantity": move.product_uom_qty, "picked": True})
        picking.with_context(skip_backorder=True).button_validate()
        if picking.state != "done":
            raise ValidationError("Stock transfer did not complete; transaction rolled back")
        return picking

    @api.model
    def import_receipt(self, payload):
        self._authorize()
        encoded = self._validate_payload(payload)
        fingerprint = hashlib.sha256(encoded.encode()).hexdigest()
        self._lock(payload["source_key"])
        record = self.search([("source_key", "=", payload["source_key"])], limit=1)
        if record:
            if record.payload_hash != fingerprint:
                raise ValidationError("Source receipt was retried with a different payload")
            return record._result()
        warehouse, supplier, stock, quarantine = self._locations()
        pickings = self._transfer(payload, "saleable", supplier, stock, warehouse.in_type_id)
        pickings |= self._transfer(payload, "damaged", supplier, quarantine, warehouse.in_type_id)
        record = self.create({"source_key": payload["source_key"], "payload_hash": fingerprint,
            "payload_json": encoded, "picking_ids": [(6, 0, pickings.ids)]})
        return record._result()

    @api.model
    def reverse_receipt(self, payload):
        self._authorize()
        encoded = self._validate_payload(payload)
        self._lock(payload["source_key"])
        record = self.search([("source_key", "=", payload["source_key"])], limit=1)
        if not record or record.payload_hash != hashlib.sha256(encoded.encode()).hexdigest():
            raise ValidationError("Matching imported receipt required for reversal")
        if record.state == "reversed":
            return record._result()
        warehouse, supplier, stock, quarantine = self._locations()
        # No silent negative external inventory when other WMS operations consumed goods.
        for location, field in [(stock, "saleable"), (quarantine, "damaged")]:
            for line in payload["lines"]:
                product = self.env["product.product"].search([("default_code", "=", line["sku"])], limit=1)
                available = self.env["stock.quant"]._get_available_quantity(product, location, strict=True)
                if available < line[field]:
                    raise ValidationError("WMS stock has moved; manual reconciliation required")
        reverse = self._transfer(payload, "saleable", stock, supplier, warehouse.out_type_id)
        reverse |= self._transfer(payload, "damaged", quarantine, supplier, warehouse.out_type_id)
        record.write({"state": "reversed", "reversal_ids": [(6, 0, reverse.ids)]})
        return record._result()
