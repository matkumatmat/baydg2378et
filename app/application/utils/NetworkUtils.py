from fastapi import Request


class NetworkUtils:
    @staticmethod
    def get_client_ip(request: Request) -> str:
        """
        Get the client IP address from the request.
        Assumes the application is running behind a proxy (like Nginx/Traefik)
        and the TrustedHostMiddleware/ProxyHeadersMiddleware is correctly configured
        to set request.client.host from X-Forwarded-For.
        """
        # If client is None (e.g. test client without internal support), return unknown
        if not request.client or not request.client.host:
            return "unknown"

        return request.client.host
