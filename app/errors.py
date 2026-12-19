"""One error handler for everything: JSON for the API, a designed page for browsers."""
from __future__ import annotations

import logging

from flask import Flask, jsonify, render_template, request
from werkzeug.exceptions import HTTPException

log = logging.getLogger(__name__)

COPY = {
    400: ("Request not accepted", "Something about that request was off. Reload the page and try again."),
    401: ("Please log in", "That needs a free Syntatic account."),
    403: ("Not allowed", "You do not have access to this."),
    404: ("Page not found", "That address does not lead anywhere. It may have moved."),
    405: ("Wrong turn", "That page does not accept this kind of request."),
    413: ("File too large", "That upload is bigger than we accept."),
    429: ("Slow down a moment", "Too many requests. Try again shortly."),
    500: ("Something broke on our side", "We have logged it. Try again in a moment."),
    502: ("Upstream problem", "A service we depend on did not answer. Try again shortly."),
    503: ("Temporarily unavailable", "This feature is not available right now."),
}


def init_app(app: Flask) -> None:
    @app.errorhandler(Exception)
    def handle(exc: Exception):
        if isinstance(exc, HTTPException):
            code, detail = exc.code or 500, exc.description
        else:
            log.exception("Unhandled error on %s", request.path)
            code, detail = 500, None
        title, default = COPY.get(code, ("Error", "Something went wrong."))
        # Custom abort() messages are written for users; Werkzeug's stock ones are not.
        message = detail if detail and not detail.startswith(("The ", "Failed", "Did not", "You don't have", "Unsupported", "The browser")) else default
        if request.path.startswith("/api/") or request.accept_mimetypes.best == "application/json":
            return jsonify(error=message, code=code), code
        return render_template("pages/error.html", code=code, title=title, message=message, page_title=title), code
