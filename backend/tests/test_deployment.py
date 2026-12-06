import importlib.util
from pathlib import Path
from types import SimpleNamespace
import pytest

ROOT = Path(__file__).resolve().parents[2]


def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / 'scripts' / f'{name}.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def args():
    return SimpleNamespace(project='docksuno-example', region='us-central1', database_location=None,
                           service='docksuno', live_model='gemini-3.8-live', public=False, apply=False, gcloud='gcloud')


def test_deployment_dry_run_never_calls_cloud(monkeypatch, capsys):
    deployment = load('deploy_cloud')
    monkeypatch.setattr(deployment.subprocess, 'run', lambda *a, **k: pytest.fail('Dry run called a subprocess'))
    deployment.preview(args())
    output = capsys.readouterr().out
    assert 'DRY RUN' in output
    assert '--no-allow-unauthenticated' in output
    assert 'FIRESTORE_EMULATOR_HOST' not in output
    assert 'operator-demo' not in output and 'supervisor-demo' not in output
    assert '--max-instances 1' in output


def test_billing_disabled_stops_before_mutation(monkeypatch):
    deployment = load('deploy_cloud')
    calls = []
    def call(self, *parts, **kwargs):
        calls.append(parts)
        if parts[:2] == ('projects', 'describe'): return {'projectNumber': '123'}
        if parts[:3] == ('billing', 'projects', 'describe'): return {'billingEnabled': False}
        pytest.fail('Cloud mutation attempted without active billing')
    monkeypatch.setattr(deployment.shutil, 'which', lambda _: '/gcloud')
    monkeypatch.setattr(deployment.Gcloud, 'call', call)
    with pytest.raises(RuntimeError, match='before any cloud mutation'):
        deployment.apply(args())
    assert len(calls) == 2


def test_existing_database_reused_and_no_legacy_auth_secrets_created(monkeypatch, tmp_path, capsys):
    deployment = load('deploy_cloud')
    calls = []
    def call(self, *parts, **kwargs):
        calls.append(parts)
        if parts[:2] == ('projects', 'describe'): return {'projectNumber': '123'}
        if parts[:3] == ('billing', 'projects', 'describe'): return {'billingEnabled': True}
        if parts[:3] == ('firestore','databases','list'): return [{'name':'projects/docksuno-example/databases/(default)', 'type':'FIRESTORE_NATIVE', 'locationId':'asia-south1'}]
        if parts[:3] == ('iam','service-accounts','list'): return [{'email':f'{name}@docksuno-example.iam.gserviceaccount.com'} for name in ['docksuno-runtime','docksuno-build','docksuno-supervisor']]
        if parts[:2] == ('secrets','list'): return [{'name':f'projects/123/secrets/docksuno-{role}-token'} for role in ['operator','supervisor']]
        if parts[:3] == ('secrets','versions','list'): return [{'name':f'projects/123/secrets/{parts[3]}/versions/7'}]
        if parts[:3] == ('run','services','describe'): return {'status':{'url':'https://docksuno-example.run.app','latestReadyRevisionName':'docksuno-00001'}}
        return None
    monkeypatch.setattr(deployment, 'ROOT', tmp_path)
    monkeypatch.setattr(deployment.shutil, 'which', lambda _: '/gcloud')
    monkeypatch.setattr(deployment.Gcloud, 'call', call)
    executed=[]
    monkeypatch.setattr(deployment.subprocess, 'run', lambda command, **kwargs: executed.append(command))
    deployment.apply(args())
    assert not any(c[:3] == ('firestore','databases','create') for c in calls)
    assert not any(c[:3] == ('secrets','versions','add') for c in calls)
    assert len(executed)==1
    assert '--set-secrets' not in executed[0]
    assert any('DOCKSUNO_DEV_AUTH=0' in value for value in executed[0])
    assert not any(c[0] == 'secrets' for c in calls)
    assert 'Reusing Firestore in asia-south1' in capsys.readouterr().out


def test_enterprise_payload_only_registers_read_only_runtime():
    enterprise=load('register_enterprise')
    name='projects/docksuno-example/locations/us-central1/reasoningEngines/12345'
    data=enterprise.payload(name)
    assert data['adkAgentDefinition']['provisionedReasoningEngine']['reasoningEngine']==name
    assert 'authorizationConfig' not in data
    assert enterprise.endpoint('docksuno-example','us','warehouse') == 'https://us-discoveryengine.googleapis.com/v1alpha/projects/docksuno-example/locations/us/collections/default_collection/engines/warehouse/assistants/default_assistant/agents'


def test_runtime_config_contains_no_role_secrets():
    runtime=load('deploy_supervisor')
    a=args(); a.public_url='https://docksuno-example.run.app'; a.model='gemini-2.5-flash'
    config=runtime.base_config(a)
    assert config['env_vars']['DOCKSUNO_AGENT_READ_ONLY']=='1'
    assert config['env_vars']['DOCKSUNO_COLLECTION_PREFIX']=='docksuno_'
    assert not any('TOKEN' in key or 'API_KEY' in key for key in config['env_vars'])
    assert config['max_instances']==1


def test_global_enterprise_uses_canonical_service_host():
    enterprise = load('register_enterprise')
    assert enterprise.endpoint('docksuno-example','global','warehouse').startswith('https://discoveryengine.googleapis.com/v1alpha/')
    assert enterprise.host('eu') == 'eu-discoveryengine.googleapis.com'


def test_runtime_project_number_and_id_normalize_to_same_resource():
    enterprise = load('register_enterprise')
    by_id = 'projects/docksuno-example/locations/us-central1/reasoningEngines/77'
    by_number = 'projects/123456789/locations/us-central1/reasoningEngines/77'
    assert enterprise.normalize_runtime(by_id, 'docksuno-example', '123456789') == by_number
    assert enterprise.normalize_runtime(by_number, 'docksuno-example', '123456789') == by_number
    with pytest.raises(ValueError):
        enterprise.normalize_runtime('projects/99999/locations/us-central1/reasoningEngines/77', 'docksuno-example', '123456789')
    assert not enterprise.same_runtime('projects/other-project/locations/us-central1/reasoningEngines/77', by_number, 'docksuno-example','123456789')


def test_runtime_update_accepts_numeric_resource_until_ownership_check():
    runtime = load('deploy_supervisor')
    a = args(); a.public_url='https://docksuno-example.run.app'; a.model='gemini-2.5-flash'
    a.existing_engine='projects/123456789/locations/us-central1/reasoningEngines/77'
    runtime.validate(a)
    a.existing_engine='projects/another-project/locations/us-central1/reasoningEngines/77'
    with pytest.raises(ValueError):
        runtime.validate(a)


def test_runtime_packaging_restores_working_directory_on_error(tmp_path):
    runtime = load('deploy_supervisor')
    before = Path.cwd()
    with pytest.raises(RuntimeError):
        with runtime.working_directory(tmp_path):
            assert Path.cwd() == tmp_path
            raise RuntimeError('simulate packaging failure')
    assert Path.cwd() == before


def test_deployment_includes_official_runtime_observability_apis():
    deployment=load('deploy_cloud')
    assert {'storage.googleapis.com','logging.googleapis.com','monitoring.googleapis.com','cloudtrace.googleapis.com','telemetry.googleapis.com'} <= set(deployment.APIS)


def test_runtime_review_url_must_be_an_origin():
    runtime=load('deploy_supervisor')
    a=args(); a.public_url='https://example.run.app/unexpected/path'; a.model='gemini-2.5-flash'; a.existing_engine=None
    with pytest.raises(ValueError,match='origin'):
        runtime.validate(a)
