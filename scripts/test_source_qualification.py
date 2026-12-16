"""Synthetic CI evidence and discovery controls. No network or product test execution."""
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import alpha_suites
import source_qualification as q


class Qualification(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 15, 20, tzinfo=timezone.utc)
        sha, self.context = "a"*40, "b"*64
        self.env = dict(GITHUB_REPOSITORY=q.REPO, GITHUB_EVENT_NAME="workflow_dispatch",
                        GITHUB_REF=q.MAIN, GITHUB_REF_PROTECTED="true", GITHUB_SHA=sha,
                        GITHUB_WORKFLOW_REF=q.REPO+"/.github/workflows/publish.yml@"+q.MAIN,
                        GITHUB_WORKFLOW_SHA=sha, GITHUB_RUN_ATTEMPT="1", MAIN_CI="89",
                        FORCE_FULL="false", GITHUB_REPOSITORY_ID="7")
        self.push = dict(self.env, GITHUB_EVENT_NAME="push")
        self.results = dict.fromkeys(q.LANES, self.context)
        identity = dict(id=7, full_name=q.REPO)
        path = ".github/workflows/ci.yml"
        completed = dict(status="completed", conclusion="success")
        attributes = dict(head_sha=sha, head_branch="main", run_attempt=1, **completed)
        self.run = dict(id=89, path=path, workflow_id=12, repository=identity,
                        head_repository=identity.copy(), event="push",
                        created_at=(self.now-timedelta(hours=1)).isoformat(),
                        updated_at=self.now.isoformat(), **attributes)
        self.branch = dict(protected=True, commit=dict(sha=sha))
        self.workflow = dict(path=path, id=12, state="active")
        jobs = []
        def add(name, steps=()):
            jobs.append(dict(name=name, id=len(jobs)+31, run_id=89, **attributes,
                             steps=[dict(name=s, **completed) for s in steps]))
        for lane in q.LANES:
            add("distributions / source ("+lane+")",
                ["Provision the isolated development environment", "Run "+lane, "Record source result"])
        add("Alpha release gate")
        add("distributions / Alpha checks")
        add("Source proof "+self.context)
        self.page = dict(jobs=jobs, total_count=len(jobs))
        self.responses = {
            "branches/main":self.branch,
            "actions/workflows/ci.yml":self.workflow,
            "actions/workflows/ci.yml/runs?branch=main&event=push&per_page=1":dict(workflow_runs=[self.run]),
            "actions/runs/89/attempts/1/jobs?per_page=100":self.page,
        }

    def decide(self):
        return q.decision(self.env, self.context, self.responses.__getitem__, self.now)[0]

    def reject(self, obj, **changes):
        for key, value in changes.items():
            with self.subTest(key=key, value=value):
                with patch.dict(obj, {key:value}):
                    self.assertEqual(self.decide(), "")

    def test_exact_origin_and_only_protected_push_issues_receipt(self):
        self.assertEqual(q.aggregate(self.push,self.results,""),self.context)
        self.assertEqual(q.aggregate(self.env,self.results,""),"unavailable")
        for change in [dict(GITHUB_EVENT_NAME="pull_request"), dict(GITHUB_RUN_ATTEMPT="2"),
                       dict(GITHUB_REF_PROTECTED="false"), dict(GITHUB_REF="refs/heads/dev")]:
            self.assertEqual(q.aggregate(self.push | change,self.results,""),"unavailable")
        proof = self.decide()
        self.assertEqual(proof, "89."+"a"*40+"."+self.context)
        self.assertEqual(q.aggregate(self.env, {"reuse":proof,"native":""},proof),"reused")

    def test_caller_boundary(self):
        self.reject(self.env, GITHUB_EVENT_NAME="pull_request", GITHUB_REPOSITORY="fork",
                    GITHUB_REF="refs/heads/other", GITHUB_REF_PROTECTED="false",
                    GITHUB_RUN_ATTEMPT="2", GITHUB_WORKFLOW_SHA="c"*40,
                    GITHUB_WORKFLOW_REF="test", GITHUB_REPOSITORY_ID="8",
                    MAIN_CI="90", FORCE_FULL="true")
        self.reject(self.branch, protected=False, commit=dict(sha="d"*40))
        self.reject(self.workflow, state="disabled_manually", id=17, path="ci.yml")

    def test_producer_boundary(self):
        self.reject(self.run, head_sha="f"*40, event="pull_request", run_attempt=2,
                    head_branch="feature", status="waiting", conclusion="failure",
                    repository=dict(id=8,full_name=q.REPO), head_repository=dict(id=7,full_name="fork"),
                    workflow_id=14, path="other.yml", id=91,
                    created_at=(self.now-timedelta(seconds=q.MAX_AGE+1)).isoformat(),
                    updated_at=(self.now+timedelta(seconds=1)).isoformat())

    def test_stale_missing_partial_duplicate_or_foreign(self):
        jobs = self.page["jobs"]
        for job in jobs:
            self.reject(job, head_sha="c"*40, head_branch="pr", run_attempt=2, run_id=90,
                        conclusion="skipped", status="queued", name="wrong")
            for step in job["steps"]:
                self.reject(step, status="pending", conclusion="skipped", name="missing")
        self.reject(self.page, total_count=101, jobs=jobs[:-1])
        for extra in (deepcopy(jobs[0]),dict(jobs[0],id=135,name="distributions / source (extra)")):
            with patch.dict(self.page,jobs=jobs+[extra],total_count=len(jobs)+1):
                self.assertEqual(self.decide(),"")

    def test_ambiguity_forces_full_source(self):
        for error in [KeyError(), TimeoutError(), subprocess.CalledProcessError(1,"gh")]:
            def missing(_):
                raise error
            self.assertEqual(q.decision(self.env,self.context,missing,self.now)[0],"")
        for self.context in ("unknown","f"*64,""):
            self.assertEqual(self.decide(),"")

    def test_no_incomplete_gate_or_transitive_reuse(self):
        proof = self.decide()
        for lane in q.LANES:
            with self.assertRaises(ValueError):
                q.aggregate(self.push, self.results | {lane:""}, "")
            self.assertEqual(q.aggregate(self.push,self.results | {lane:"f"*64},""),"unavailable")
        for env,results,claim in [(self.push,{"reuse":proof},proof),
                                  (self.env,{},proof), (self.env,{"reuse":proof},""),
                                  (self.env,self.results | {"reuse":proof},proof),
                                  (self.env,{"reuse":proof},"90."+proof[3:]),
                                  (self.env,{"reuse":"fake"},"fake")]:
            with self.assertRaises(ValueError):
                q.aggregate(env,results,claim)


class Partition(unittest.TestCase):
    def test_exact_discovery_parity(self):
        directory = alpha_suites.CORE/"mc_world/tests"
        expected = {p.stem for p in directory.glob("test*.py")} - {"test_scope","test_identity_contract"}
        groups = [alpha_suites.world_cases(i) for i in range(4)]
        self.assertTrue(all(groups))
        self.assertCountEqual(sum(groups,[]),expected)
        self.assertEqual(alpha_suites.world_cases(),sorted(expected))
        with self.assertRaises(ValueError):
            alpha_suites.world_cases(4)

    def test_new_module_is_assigned_once_and_failure_propagates(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(alpha_suites,"CORE",Path(folder)):
            tests = Path(folder)/"mc_world/tests"
            tests.mkdir(parents=True)
            for name in ("identity_contract","scope","a","b","c","d","new"):
                (tests/("test_"+name+".py")).touch()
            groups = [alpha_suites.world_cases(i) for i in range(4)]
            self.assertEqual(sum(groups,[]).count("test_new"),1)
            with patch.object(subprocess,"run",return_value=subprocess.CompletedProcess([],1)):
                with self.assertRaises(SystemExit):
                    alpha_suites.world(0)
