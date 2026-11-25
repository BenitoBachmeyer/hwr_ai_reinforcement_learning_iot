from flask import Flask, request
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

@server.route("/r/<resource_id>", methods=["GET"])
def get_resource(resource_id):
    path = f"/r/{resource_id}"
    snapshot = room.snapshot()

    if path not in snapshot:
        return {"error": "Unknown resource"}, 404

    return {
        "value": snapshot[path],
        "links": [],
    }

@server.route("/r/<resource_id>", methods=["POST", "DELETE"])
def change_resource(resource_id):
    path = f"/r/{resource_id}"

    status = room.apply(request.method, path)

    return {"status": status}, status

if __name__ == "__main__":
    server.run(debug=True)