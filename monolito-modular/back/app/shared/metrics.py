from prometheus_client import Counter, Gauge, Histogram

HTTP_REQUESTS = Counter(
    "modular_http_requests_total",
    "Total HTTP requests by module",
    ["modulo", "method", "status"],
)

HTTP_DURATION = Histogram(
    "modular_http_request_duration_seconds",
    "HTTP request duration by module in seconds",
    ["modulo"],
    buckets=(0.002, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0),
)

RAM_GAUGE = Gauge(
    "modular_ram_mb",
    "Process RAM usage in MB",
)

PEDIDOS_TOTAL_GAUGE = Gauge(
    "modular_pedidos_total",
    "Total orders in pedidos schema",
)

PEDIDO_INTERNO_MS_GAUGE = Gauge(
    "modular_pedido_interno_ms",
    "Last internal order creation duration in ms",
)

REPORTES_CIRCUIT_OPEN_GAUGE = Gauge(
    "modular_reportes_circuit_open",
    "1 if reportes circuit breaker is open, 0 if closed",
)

EVENTOS_TOTAL_GAUGE = Gauge(
    "modular_eventos_total",
    "Total internal domain events published",
)
