from pathlib import Path

from dotenv import load_dotenv
from flask import Flask

from config import Config
from app.extensions import db, migrate

load_dotenv()


def create_app(config_class=Config):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_class)

    Path(app.instance_path).mkdir(parents=True, exist_ok=True)

    db.init_app(app)
    migrate.init_app(app, db)

    from app import models  # noqa: F401
    from app.routes.main import main_bp

    app.register_blueprint(main_bp)

    return app
