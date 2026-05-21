# Monitoring & Audit Log Queries

The Fraud Analysis Engine emits structured JSON logs. Use the following queries in tools like `jq`, Splunk, or Datadog to identify abuse, unauthorized access, and performance spikes.

## 1. Finding Authentication Failures (Brute Force Detection)
Identify IPs with multiple authentication failures.

**jq:**
```bash
docker logs fraud_backend | grep 'Request Completed' | jq 'select(.extra_info.event_type == "auth_failure") | .extra_info.ip_address' | sort | uniq -c
```

## 2. Detecting Rate Limit Exceeded (DoS Attempts)
Find users or IPs that are hitting the rate limiter frequently.

**jq:**
```bash
docker logs fraud_backend | grep 'Request Completed' | jq 'select(.extra_info.event_type == "rate_limit_exceeded") | {user: .extra_info.user_id, ip: .extra_info.ip_address, endpoint: .extra_info.url}'
```

## 3. Isolating a Specific User's Session
Trace all activity for a specific user ID to see what files they analyzed.

**jq:**
```bash
docker logs fraud_backend | grep 'Request Completed' | jq 'select(.extra_info.user_id == "admin") | {time: .timestamp, endpoint: .extra_info.url, status: .extra_info.status_code}'
```

## 4. Finding Expensive Requests (Latency Spikes)
Identify analysis requests taking longer than 5 seconds.

**jq:**
```bash
docker logs fraud_backend | grep 'Request Completed' | jq 'select(.extra_info.process_time > 5.0) | {endpoint: .extra_info.url, latency: .extra_info.process_time, user: .extra_info.user_id}'
```

## 5. Correlating a specific Request ID
If a user reports an error, search the exact `request_id` to trace its journey (Incoming -> Completed/Failed).

**jq:**
```bash
docker logs fraud_backend | jq 'select(.extra_info.request_id == "<UUID_HERE>")'
```
