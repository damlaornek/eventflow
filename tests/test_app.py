from app import create_app


def test_homepage_loads():
    app = create_app()
    app.config.update(TESTING=True, SQLALCHEMY_DATABASE_URI="sqlite://")

    with app.app_context():
        from app.extensions import db
        db.create_all()
        response = app.test_client().get("/")
        assert response.status_code == 200
        assert b"EventFlow" in response.data
        db.drop_all()
