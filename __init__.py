import azure.functions as func
from http_handler import handle_http_request

# Azure Function入口,绑定HTTP触发器
def main(req: func.HttpRequest) -> func.HttpResponse:
    """Azure Function入口:接收HTTP请求并转发给处理函数"""
    return handle_http_request(req)