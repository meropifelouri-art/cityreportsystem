from flask import Flask   # the Flask framework

server = Flask(__name__)   # create the Flask application, named "server"

from app import routes     # load the routes so they attach to "server"