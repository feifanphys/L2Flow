"""DepthScope entry point."""

from L2Flow.app import create_app


if __name__ == "__main__":
    app = create_app()
    app.run(debug=False)
