from rest_framework.renderers import JSONRenderer


class StandardJSONRenderer(JSONRenderer):
    """
    Custom JSON renderer that wraps standard DRF responses in a consistent API envelope:
    {
        "success": true,
        "data": ...,
        "message": "Operation successful"
    }
    """
    def render(self, data, accepted_media_type=None, renderer_context=None):
        if renderer_context is None:
            return super().render(data, accepted_media_type, renderer_context)

        response = renderer_context.get('response')
        if response is None:
            return super().render(data, accepted_media_type, renderer_context)

        status_code = response.status_code

        # If HTTP status is 204 No Content, don't wrap with a body
        if status_code == 204:
            return super().render(None, accepted_media_type, renderer_context)

        # If response already contains 'success' key, preserve it (e.g. error handlers or custom views)
        if isinstance(data, dict) and 'success' in data:
            return super().render(data, accepted_media_type, renderer_context)

        # Check if this is an error response
        if status_code >= 400:
            error_payload = {
                'success': False,
                'error': {
                    'code': 'HTTP_ERROR',
                    'message': 'An error occurred while processing your request.',
                    'details': data,
                }
            }
            return super().render(error_payload, accepted_media_type, renderer_context)

        # Success payload wrapping
        message = 'Operation successful'
        payload_data = data

        if isinstance(data, dict) and '_message' in data:
            message = data.pop('_message')

        wrapped_data = {
            'success': True,
            'data': payload_data,
            'message': message,
        }

        return super().render(wrapped_data, accepted_media_type, renderer_context)
