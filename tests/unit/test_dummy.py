# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     https://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
"""
Unit tests for agent utilities: audit logging, schema models, config.
"""

import json

from app.agent import SentryState, RouteOutput, AnalysisOutput, RemediationOutput, audit_log


def test_sentry_state_defaults() -> None:
    """SentryState initializes with correct defaults."""
    state = SentryState()
    assert state.original_input == ""
    assert state.clean_input == ""
    assert state.target_file == "logs/server.log"
    assert state.security_violation is False
    assert state.approval_status == ""


def test_route_output_schema() -> None:
    """RouteOutput schema parses valid action values."""
    route = RouteOutput(action="analyze", target_file="logs/server.log", target_service="")
    assert route.action == "analyze"
    assert route.target_file == "logs/server.log"


def test_analysis_output_schema() -> None:
    """AnalysisOutput schema stores analysis results correctly."""
    analysis = AnalysisOutput(
        has_error=True,
        error_summary="Memory error in auth service",
        traceback="MemoryError: Out of memory",
        affected_service="auth_service"
    )
    assert analysis.has_error is True
    assert "auth_service" in analysis.affected_service


def test_remediation_output_schema() -> None:
    """RemediationOutput schema validates remediation actions."""
    remediation = RemediationOutput(
        service_name="auth_service",
        action="restart_service",
        severity="high",
        explanation="Service is out of memory."
    )
    assert remediation.action == "restart_service"
    assert remediation.severity == "high"


def test_audit_log_writes_to_file(tmp_path, monkeypatch) -> None:
    """audit_log writes a valid JSON entry to audit_log.json."""
    log_file = tmp_path / "audit_log.json"
    monkeypatch.chdir(tmp_path)
    audit_log("test_event", {"key": "value"}, severity="INFO")
    assert log_file.exists()
    with open(log_file) as f:
        entry = json.loads(f.readline())
    assert entry["event_type"] == "test_event"
    assert entry["severity"] == "INFO"
    assert entry["details"] == {"key": "value"}

