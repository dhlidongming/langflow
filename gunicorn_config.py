# gunicorn_config.py

# 指定绑定地址和端口，默认是 127.0.0.1:8000
bind = "0.0.0.0:80"

# 指定 worker 数量，可以根据应用的需求和服务器的CPU核数调整
workers = 2

# 使用 Uvicorn 工作类型
# worker_class = "uvicorn.workers.UvicornWorker"
worker_class = "langflow.server.LangflowUvicornWorker"
logger_class = "langflow.server.Logger"

# 设置超时时间（秒）
timeout = 3600

# 设置日志级别：'debug', 'info', 'warning', 'error', 'critical'
loglevel = "debug"