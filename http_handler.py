import json
import azure.functions as func
from diagnosis_service import run_diagnosis

def handle_http_request(req: func.HttpRequest) -> func.HttpResponse:
    """处理HTTP请求:解析参数→调用诊断→返回响应"""
    try:
        # 1. 解析请求体(JSON格式)
        req_body = req.get_json()
        log_urls = req_body.get("log_urls", [])
        unit_tests = req_body.get("unit_tests", [])

        # 2. 校验必填参数
        if not log_urls or not isinstance(log_urls, list):
            return func.HttpResponse(
                json.dumps({"status": "error", "message": "请提供有效的log_urls列表"}),
                mimetype="application/json",
                status_code=400
            )
        if not isinstance(unit_tests, list):
            return func.HttpResponse(
                json.dumps({"status": "error", "message": "unit_tests必须是列表格式"}),
                mimetype="application/json",
                status_code=400
            )

        # 3. 调用诊断服务
        result = run_diagnosis(log_urls, unit_tests)

        # 4. 生成响应
        status_code = 200 if result["status"] == "success" else 500
        return func.HttpResponse(
            json.dumps(result, ensure_ascii=False),
            mimetype="application/json",
            status_code=status_code
        )

    except json.JSONDecodeError:
        return func.HttpResponse(
            json.dumps({"status": "error", "message": "请求体不是有效的JSON"}),
            mimetype="application/json",
            status_code=400
        )
    except Exception as e:
        return func.HttpResponse(
            json.dumps({"status": "error", "message": f"服务器错误:{str(e)}"}),
            mimetype="application/json",
            status_code=500
        )