"""AWS Lambda entry point for the Flask application."""

from apig_wsgi import make_lambda_handler

from app import create_app

application = create_app()
handler = make_lambda_handler(application)
