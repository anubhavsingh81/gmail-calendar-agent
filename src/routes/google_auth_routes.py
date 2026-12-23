import json
import os
import secrets

from cryptography.fernet import InvalidToken
from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from google_auth_oauthlib.flow import Flow

from authorization.google_auth import GoogleAuth
from configurations.container import Container
from configurations.google_auth_config import GoogleAuthConfig
from configurations.logger import AppLogger

logger = AppLogger.get_logger(__name__)

router = APIRouter(prefix="/auth/google", tags=["google-auth"])

# google-auth-oauthlib refuses to exchange a code over a plain http redirect_uri;
# our redirect_uri is http://localhost for local dev, so this bypass is required.
os.environ.setdefault("OAUTHLIB_INSECURE_TRANSPORT", "1")

# Google commonly returns a granted scope list that differs slightly from what
# was requested (different ordering, "email" instead of the full userinfo.email
# URL, or a scope the user didn't grant) — harmless, but oauthlib treats any
# mismatch as a hard error unless this is set.
os.environ.setdefault("OAUTHLIB_RELAX_TOKEN_SCOPE", "1")


def _build_flow(code_verifier: str | None = None) -> Flow:
    config = Container().resolve(GoogleAuthConfig)
    return Flow.from_client_secrets_file(
        config.google_client_secrets_path,
        scopes=GoogleAuth.SCOPES,
        redirect_uri=config.google_oauth_redirect_uri,
        code_verifier=code_verifier,
    )


@router.get("/login")
async def login(user_id: str = Query(...)):
    # We generate the PKCE code_verifier ourselves (rather than letting Flow
    # autogenerate one) because the /callback request builds a brand new Flow
    # object and would otherwise have no way to know the verifier used here.
    # It round-trips through Google in the encrypted state param, alongside
    # the user_id.
    code_verifier = secrets.token_urlsafe(64)
    flow = _build_flow(code_verifier=code_verifier)

    state_payload = json.dumps({"user_id": user_id, "code_verifier": code_verifier})
    state = GoogleAuth().fernet.encrypt(state_payload.encode()).decode()

    authorization_url, _ = flow.authorization_url(
        access_type="offline",
        include_granted_scopes="true",
        prompt="consent",
        state=state,
    )

    return RedirectResponse(authorization_url)


@router.get("/callback")
async def callback(request: Request):
    error = request.query_params.get("error")
    if error:
        raise HTTPException(status_code=400, detail=f"Google OAuth error: {error}")

    state = request.query_params.get("state")
    if not state:
        raise HTTPException(status_code=400, detail="Missing state parameter")

    try:
        state_payload = json.loads(GoogleAuth().fernet.decrypt(state.encode()).decode())
        user_id = state_payload["user_id"]
        code_verifier = state_payload["code_verifier"]
    except (InvalidToken, json.JSONDecodeError, KeyError) as e:
        raise HTTPException(
            status_code=400, detail="Invalid or expired state parameter"
        ) from e

    flow = _build_flow(code_verifier=code_verifier)

    try:
        flow.fetch_token(authorization_response=str(request.url))
    except Exception as e:
        logger.exception(f"Failed to exchange Google authorization code: {e}")
        raise HTTPException(
            status_code=400, detail="Failed to complete Google authorization"
        ) from e

    GoogleAuth().store_credentials(user_id, flow.credentials)

    logger.info(f"Stored Google credentials for user '{user_id}'")

    return HTMLResponse(
        "<html><body><h3>Google account connected successfully. "
        "You can close this window.</h3></body></html>"
    )
