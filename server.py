from flask import Flask, request, Response
from room import Room

server = Flask(__name__)
room = Room()

EXTRA_RESOURCES_COUNT = 0 # allowed values: 0, 10, 50

if EXTRA_RESOURCES_COUNT not in (0, 10, 50):
    raise ValueError("EXTRA_RESOURCES_COUNT must be 0, 10 or 50")
@server.route("/", methods=["GET"])
def root():
        links = [
                {"href": "/r/17"},
                {"href": "/r/42"},
                {"href": "/r/83"},
                {"href": "/r/96"},
            ]

        for index in range(EXTRA_RESOURCES_COUNT):
            links.append({"href": f"/extra/{index}"})

        return {"links": links}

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
    "/extra/<int:resource_id>",
    methods=["GET"],
    provide_automatic_options=False,
)
def get_extra(resource_id):
    if not 0 <= resource_id < EXTRA_RESOURCES_COUNT:
        return {"error": "Unknown resource"}, 404

    return {
        "value": 0,
        "links": [],
    }

@server.route(
    "/extra/<int:resource_id>",
    methods=["POST", "DELETE"],
    provide_automatic_options=False,
)
def change_extra_resource(resource_id):
    print(f"change_extra_resource called with resource_id={resource_id} and method={request.method}")
    if not 0 <= resource_id < EXTRA_RESOURCES_COUNT:
            return {"error": "Unknown resource"}, 404
    if request.method == "POST" or request.method == "DELETE":
        return {"status": 200}, 200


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

@server.route("/extra/<int:resource_id>", methods=["OPTIONS"])
def resource_extra(resource_id):
    if not 0 <= resource_id < EXTRA_RESOURCES_COUNT:
        return {"error": "Unknown resource"}, 404

    return Response(
        status=200,
        headers={"Allow": "GET, HEAD, OPTIONS"}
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