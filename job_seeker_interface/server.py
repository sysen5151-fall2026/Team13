"""Web entry point for the Job Seeker (X.1) and the A3 internal-flow operations.

Standard library only (see docs/adr/0002-demo-web-interface.md). Every route below is an
operation in contracts/api-v1.yaml; the operation ids must match (checked by the tests).
"""

from __future__ import annotations

import json
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from matching_service import admin
import resume_profile
from resume_profile.profile_store import (
    get_profile,
    public_profile,
    update_profile,
    create_profile,
    reset_profile,
)
import job_posting_source
from employer_recruiter_console import get_ranked_candidates
from matching_service import get_ranked_recommendations
from matching_service import a6_monitor_and_support_platform_operations as a6
from matching_service.a1_manage_candidate_and_job_information import get_candidate_and_job_information
from matching_service.a2_retrieve_job_listings import retrieve_job_listings
from matching_service.prepare_matching_requests import (
    MatchingRequestError,
    apply_recovery_instructions,
    assemble_matching_information,
    construct_structured_matching_requests,
    receive_recommendation_requests,
)

STATIC = Path(__file__).parent / "static"


class ApiError(Exception):
    def __init__(self, code: int, body: dict):
        self.code, self.body = code, body


def _a3_error(error: MatchingRequestError) -> ApiError:
    return ApiError(422, {"stage": error.stage, "state": "failed",
                          "failure_category": error.failure_category, "detail": error.detail})


# ---- handlers (body, path match) -> response dict ----

def list_job_seekers(body, m):
    return {"job_seekers": resume_profile.list_job_seekers()}


def get_candidate_profile_api(body, m):
    profile = get_profile(m.group("profile_id"))

    if profile is None:
        raise ApiError(404, {
            "detail": "Unknown candidate profile"
        })

    return {"profile": public_profile(profile)}


def create_candidate_profile_api(body, m):
    try:
        return {"profile": create_profile(body)}
    except ValueError as e:
        raise ApiError(400, {"detail": str(e)})


def update_candidate_profile_api(body, m):
    profile_id = m.group("profile_id")

    if get_profile(profile_id) is None:
        raise ApiError(404, {
            "detail": "Unknown candidate profile"
        })

    try:
        return {
            "profile": update_profile(profile_id, body)
        }
    except ValueError as e:
        raise ApiError(400, {"detail": str(e)})


def reset_candidate_profile_api(body, m):
    profile_id = m.group("profile_id")

    if get_profile(profile_id) is None:
        raise ApiError(404, {
            "detail": "Unknown candidate profile"
        })

    try:
        return {
            "profile": reset_profile(profile_id)
        }
    except ValueError as e:
        raise ApiError(400, {"detail": str(e)})



def create_recommendations(body, m):
    feed = body.pop("listing_feed", "standard")
    return get_ranked_recommendations(body, listing_feed=feed)


def list_jobs(body, m):
    return {"jobs": job_posting_source.get_job_listings("standard")}



def create_candidate_recommendations(body, m):
    """Support existing jobs and temporary custom hiring criteria."""

    job_id = body.get("job_id")
    custom_job = body.get("custom_job")
    max_results = body.get("max_results", 3)

    if type(max_results) is not int or not 1 <= max_results <= 10:
        raise ApiError(400, {
            "detail": "max_results must be an integer from 1 to 10"
        })

    # Exactly one job source is required.
    if (job_id is None) == (custom_job is None):
        raise ApiError(400, {
            "detail": "Provide either job_id or custom_job, not both"
        })

    if job_id is not None:
        if not isinstance(job_id, str) or not job_id.strip():
            raise ApiError(400, {
                "detail": "job_id must be a nonempty string"
            })

        job_id = job_id.strip()

        if not any(
            j["job_id"] == job_id
            for j in job_posting_source.get_job_listings("standard")
        ):
            raise ApiError(404, {
                "detail": "unknown job_id"
            })

    if custom_job is not None and not isinstance(custom_job, dict):
        raise ApiError(400, {
            "detail": "custom_job must be an object"
        })

    try:
        return get_ranked_candidates(
            job_id=job_id,
            max_results=max_results,
            custom_job=custom_job,
        )

    except MatchingRequestError as e:
        raise _a3_error(e)

    except ValueError as e:
        raise ApiError(400, {
            "detail": str(e)
        })

    except Exception:
        raise ApiError(503, {
            "detail": (
                "Candidate matching is temporarily "
                "unavailable. Please retry."
            )
        })


def validate_recommendation_request(body, m):                      # A3.1: [1] -> [1.1]
    try:
        return receive_recommendation_requests(body)
    except MatchingRequestError as e:
        raise _a3_error(e)


def assemble_matching_info(body, m):                                # A3.2: [1.1] + [2] + [4] -> [4.1]
    validated = body.get("validated_recommendation_request") or {}
    try:
        return assemble_matching_information(
            validated,
            get_candidate_and_job_information(validated.get("job_seeker_id", "")),
            retrieve_job_listings(body.get("listing_feed", "standard")),
        )
    except (MatchingRequestError, KeyError) as e:
        if isinstance(e, KeyError):
            raise ApiError(400, {"detail": f"missing field {e}"})
        raise _a3_error(e)


def construct_structured_request(body, m):                          # A3.3: [4.1] (+ control) -> [5]
    try:
        return construct_structured_matching_requests(
            body["assembled_matching_information"], body.get("recovery_execution_control")
        )
    except MatchingRequestError as e:
        raise _a3_error(e)
    except KeyError as e:
        raise ApiError(400, {"detail": f"missing field {e}"})


def get_matching_request_status(body, m):                           # A3.4 -> A6 status record
    history = a6.status_history(m.group("request_id"))
    if not history:
        raise ApiError(404, {"detail": "unknown request_id"})
    return {"request_id": m.group("request_id"), "matching_request_status": history}


def apply_recovery(body, m):                                         # A3.5: Recovery Instructions -> control
    control = apply_recovery_instructions(body, m.group("request_id"))
    return {"recovery_execution_control": control}


ROUTES = [
    ("GET", r"/api/v1/profiles/(?P<profile_id>[\w-]+)", "getCandidateProfile", get_candidate_profile_api),
    ("POST", r"/api/v1/profiles", "createCandidateProfile", create_candidate_profile_api),
    ("POST", r"/api/v1/profiles/(?P<profile_id>[\w-]+)", "updateCandidateProfile", update_candidate_profile_api),
    ("POST", r"/api/v1/profiles/(?P<profile_id>[\w-]+)/reset", "resetCandidateProfile", reset_candidate_profile_api),

    ("GET", r"/api/v1/jobs", "listJobs", list_jobs),
    ("POST", r"/api/v1/candidate-recommendations", "createCandidateRecommendations", create_candidate_recommendations),
    ("GET",  r"/api/v1/job-seekers", "listJobSeekers", list_job_seekers),
    ("POST", r"/api/v1/recommendations", "createRecommendations", create_recommendations),
    ("POST", r"/api/v1/matching-requests/validate", "validateRecommendationRequest", validate_recommendation_request),
    ("POST", r"/api/v1/matching-requests/assemble", "assembleMatchingInformation", assemble_matching_info),
    ("POST", r"/api/v1/matching-requests/construct", "constructStructuredMatchingRequest", construct_structured_request),
    ("GET",  r"/api/v1/matching-requests/(?P<request_id>[\w-]+)/status", "getMatchingRequestStatus", get_matching_request_status),
    ("POST", r"/api/v1/matching-requests/(?P<request_id>[\w-]+)/recovery", "applyRecoveryInstructions", apply_recovery),
]


def dispatch(method: str, path: str, body: dict) -> tuple[int, dict]:
    """Route a request; used by the HTTP handler and directly by the tests."""
    if admin.blocked(method, path):
        return 403, {"detail": "Operation denied by administrator policy"}
    for route_method, pattern, _op, handler in ROUTES:
        m = re.fullmatch(pattern, path)
        if m and route_method == method:
            try:
                return 200, handler(dict(body or {}), m)
            except ApiError as e:
                return e.code, e.body
    return 404, {"detail": "not found"}


class Handler(BaseHTTPRequestHandler):
    def _send(self, code: int, payload: bytes, ctype: str):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def _json(self, code: int, data: dict):
        self._send(code, json.dumps(data, indent=2).encode(), "application/json")

    def do_GET(self):
        path = urlsplit(self.path).path
        pages = {
            "/": "home.html",
            "/home": "home.html",
            "/index.html": "index.html",
            "/seeker": "index.html",
            "/employer": "employer.html",
            "/profile": "profile.html",
            "/admin": "admin.html",
        }
        if path in pages:
            page = STATIC / pages[path]
            if page.is_file():
                return self._send(200, page.read_bytes(), "text/html; charset=utf-8")
            return self._json(404, {"detail": "Page not installed yet"})
        if path.startswith("/admin-api/"):
            return self._json(*admin.handle("GET", path, {}, self.headers.get("Authorization", "")))
        self._json(*dispatch("GET", path, {}))

    def do_POST(self):
        length = int(self.headers.get("Content-Length") or 0)
        try:
            body = json.loads(self.rfile.read(length) or b"{}")
        except json.JSONDecodeError:
            return self._json(400, {"detail": "body must be JSON"})
        path = urlsplit(self.path).path
        body = body if isinstance(body, dict) else {}
        if path.startswith("/admin-api/"):
            return self._json(*admin.handle("POST", path, body, self.headers.get("Authorization", "")))
        self._json(*dispatch("POST", path, body))

    def log_message(self, fmt, *args):
        print("  " + fmt % args)


def serve(host: str = "127.0.0.1", port: int = 8000) -> None:
    server = ThreadingHTTPServer((host, port), Handler)
    print(f"AI Job Matching Platform running at http://{host}:{port}  (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()