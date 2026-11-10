# Entry point.
#   python app.py                 start the web interface at http://127.0.0.1:8000
#   python app.py --cli JS-001    run UC.1 once in the terminal

from __future__ import annotations

import sys

from job_seeker_interface import display_recommendations, request_recommendations


def main() -> None:
    if len(sys.argv) > 1 and sys.argv[1] == "--cli":
        job_seeker_id = sys.argv[2] if len(sys.argv) > 2 else "JS-001"
        display_recommendations(request_recommendations(job_seeker_id))   # steps 1 and 10
        return
    from job_seeker_interface.server import serve
    port = int(sys.argv[sys.argv.index("--port") + 1]) if "--port" in sys.argv else 8000
    serve(port=port)


if __name__ == "__main__":
    main()
