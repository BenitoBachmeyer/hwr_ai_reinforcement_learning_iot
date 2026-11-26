from flask import Flask, request, Response
from room import Room

server = Flask(__name__)
room = Room()
@server.route("/", methods=["GET"])
def root():
        return {
            "links": [
                {"href": "/r/17"},
                {"href": "/r/42"},
                {"href": "/r/83"},
                {"href": "/r/96"},
            ]
        }

@server.route(
    "/r/<resource_id>",
    methods=["GET"],
    provide_automatic_options=False,
)
def get_resource(resource_id):
    path = f"/r/{resource_id}"
    snapshot = room.snapshot()

    if path not in snapshot:
        return {"error": "Unknown resource"}, 404

    return {
        "value": snapshot[path],
        "links": [],
    }

@server.route(
    "/r/<resource_id>",
    methods=["POST", "DELETE"],
    provide_automatic_options=False,
)
def change_resource(resource_id):
    path = f"/r/{resource_id}"

    status = room.apply(request.method, path)

    return {"status": status}, status

@server.route("/r/<resource_id>", methods=["OPTIONS"])
def resource_options(resource_id):
    path = f"/r/{resource_id}"
    if path not in room.snapshot():
        return {"error": "Unknown resource"}, 404

    return Response(
        status=200,
        headers={"Allow": "GET, HEAD, OPTIONS, POST, DELETE"}
    )

@server.route("/admin/reset", methods=["POST"])
def admin_reset():
    room.reset()
    return {"status": "ok"}

if __name__ == "__main__":
    server.run(
        debug=False,
        host="127.0.0.1",
        threaded=False,
    )