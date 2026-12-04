location /api/ {
    client_max_body_size 64k;
    proxy_pass http://127.0.0.1:8090;
    proxy_read_timeout 240s;
}
