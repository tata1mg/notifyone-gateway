from app.framework import server
from app.framework.settings import CONFIG
from app.listeners import listeners
from app.routes import blueprint_group

if __name__ == "__main__":

    # register combined blueprint group here.
    # these blueprints are defined in the routes directory and has to be
    # collected in init file otherwise route will end up with 404 error.
    server.run(blueprint_group, listeners, CONFIG)
