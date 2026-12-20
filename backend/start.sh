uvicorn main:app --host 0.0.0.0 --port ${PORT:-10000} --timeout-graceful-shutdown 10
