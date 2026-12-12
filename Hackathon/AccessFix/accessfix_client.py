"""Claude Managed Agent client for AccessFix Chicago."""
import json
import os

import anthropic
from dotenv import load_dotenv

try:
    import streamlit as st
except ImportError:
    st = None

load_dotenv()

BETA_HEADER = "managed-agents-2026-04-01"


class ConfigError(Exception):
    """Missing or invalid configuration (safe to show)."""


class AgentError(Exception):
    """Service failure (safe to show; never contains credentials)."""


REQUIRED = [
    "ANTHROPIC_API_KEY",
    "ACCESSFIX_AGENT_ID",
    "ACCESSFIX_ENVIRONMENT_ID",
    "ACCESSFIX_VAULT_ID",
]


def _setting(name, default=None):
    value = os.environ.get(name)
    if not value and st is not None:
        try:
            value = st.secrets.get(name)
        except Exception:
            value = None
    return str(value).strip() if value else default


def missing_settings():
    return [n for n in REQUIRED if not _setting(n)]


def _api_error_text(e):
    """Real server error message (describes the request, never the API key)."""
    status = getattr(e, "status_code", "?")
    body = getattr(e, "body", None)
    msg = None
    if isinstance(body, dict):
        err = body.get("error", body)
        msg = err.get("message") if isinstance(err, dict) else str(err)
    if not msg:
        msg = getattr(e, "message", None) or str(e)
    return f"HTTP {status}: {msg}"


def extract_json(raw):
    raw = (raw or "").strip()
    if raw.startswith("```"):
        raw = raw.strip("`")
        if raw.lower().startswith("json"):
            raw = raw[4:]
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        start, end = raw.find("{"), raw.rfind("}")
        if start != -1 and end > start:
            try:
                return json.loads(raw[start : end + 1])
            except json.JSONDecodeError:
                pass
    raise ValueError("The assistant returned a response that could not be read.")


class AccessFixClient:
    def __init__(self):
        missing = missing_settings()
        if missing:
            raise ConfigError("Missing settings: " + ", ".join(missing))
        self.client = anthropic.Anthropic(
            api_key=_setting("ANTHROPIC_API_KEY"),
            default_headers={"anthropic-beta": BETA_HEADER},
        )
        self.agent_id = _setting("ACCESSFIX_AGENT_ID")
        self.environment_id = _setting("ACCESSFIX_ENVIRONMENT_ID")
        self.vault_id = _setting("ACCESSFIX_VAULT_ID")
        # Optional pin. Leave unset to always use the latest version (v4).
        v = _setting("ACCESSFIX_AGENT_VERSION")
        self.agent_version = None
        if v:
            try:
                self.agent_version = int(v)
            except ValueError:
                raise ConfigError("ACCESSFIX_AGENT_VERSION must be a number, or leave it unset.")

    def diagnose(self):
        """List of (check, ok, detail). Never includes credentials."""
        out = []
        try:
            a = self.client.beta.agents.retrieve(self.agent_id)
            ver = getattr(a, "version", "?")
            out.append(("Agent exists", True, f"{self.agent_id} (latest version: {ver})"))
            if self.agent_version and str(ver) != str(self.agent_version):
                out.append(("Version pin", False,
                            f"Pinned to v{self.agent_version} but latest is v{ver}. "
                            "Remove ACCESSFIX_AGENT_VERSION from your settings."))
        except anthropic.APIStatusError as e:
            out.append(("Agent exists", False, _api_error_text(e)))
        except Exception as e:
            out.append(("Agent exists", False, f"Check could not run: {type(e).__name__}"))
        try:
            env = self.client.beta.environments.retrieve(self.environment_id)
            net = getattr(getattr(env, "config", None), "networking", None)
            out.append(("Environment exists", True, f"{self.environment_id}; networking: {net}"))
        except anthropic.APIStatusError as e:
            out.append(("Environment exists", False, _api_error_text(e)))
        except Exception as e:
            out.append(("Environment exists", False, f"Check could not run: {type(e).__name__}"))
        try:
            self.client.beta.vaults.retrieve(self.vault_id)
            out.append(("Vault exists", True, self.vault_id))
        except anthropic.APIStatusError as e:
            out.append(("Vault exists", False, _api_error_text(e)))
        except Exception as e:
            out.append(("Vault exists", False, f"Check could not run: {type(e).__name__}"))
        return out

    def create_session(self):
        # A plain agent ID string always uses the latest version.
        agent_ref = (
            {"type": "agent", "id": self.agent_id, "version": self.agent_version}
            if self.agent_version
            else self.agent_id
        )
        try:
            session = self.client.beta.sessions.create(
                agent=agent_ref,
                environment_id=self.environment_id,
                vault_ids=[self.vault_id],
            )
            return session.id
        except anthropic.AuthenticationError:
            raise AgentError("The API key was rejected. Check ANTHROPIC_API_KEY.")
        except anthropic.APIConnectionError:
            raise AgentError("Could not reach the service. Check your connection.")
        except anthropic.APIStatusError as e:
            raise AgentError("Session creation failed. " + _api_error_text(e))

    def ask(self, session_id, prompt):
        """Open the event stream first, then send the user message."""
        chunks = []
        try:
            with self.client.beta.sessions.events.stream(session_id) as stream:
                self.client.beta.sessions.events.send(
                    session_id,
                    events=[{
                        "type": "user.message",
                        "content": [{"type": "text", "text": prompt}],
                    }],
                )
                for event in stream:
                    etype = getattr(event, "type", "")
                    if etype == "agent.message":
                        for block in event.content:
                            if getattr(block, "type", "") == "text":
                                chunks.append(block.text)
                    elif etype == "session.error":
                        detail = getattr(event, "error", None) or getattr(event, "message", "")
                        raise AgentError(f"The research session reported an error: {detail}")
                    elif etype == "session.status_idle":
                        break
        except AgentError:
            raise
        except anthropic.APIConnectionError:
            raise AgentError("Network problem while researching. Please try again.")
        except anthropic.APIStatusError as e:
            raise AgentError("Request failed. " + _api_error_text(e))

        try:
            data = extract_json("".join(chunks))
        except ValueError as e:
            raise AgentError(str(e))
        if not isinstance(data, dict) or not isinstance(data.get("issues"), list):
            raise AgentError("The response was missing the list of issues.")
        return data