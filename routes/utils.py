from flask import jsonify

def api_response(success=True, data=None, message=None, error=None, details=None, status=200):
    response = {'success': success}
    if data is not None: response['data'] = data
    if message is not None: response['message'] = message
    if error is not None: response['error'] = error
    if details is not None: response['details'] = details
    return jsonify(response), status

def api_error(error, details=None, status=400):
    return api_response(success=False, error=error, details=details, status=status)

def api_success(data=None, message=None, status=200):
    return api_response(success=True, data=data, message=message, status=status)
