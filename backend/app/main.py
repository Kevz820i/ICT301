from fastapi import FastAPI


def create_app() -> FastAPI:
    return FastAPI(title="ICT301 API")


app = create_app()
