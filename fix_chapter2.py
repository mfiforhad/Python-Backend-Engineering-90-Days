with open('F:/Backend Development with Fast API/book/01-web-fundamentals.md', 'r', encoding='utf-8') as f:
    content = f.read()

old = """### Exercise 1 \u2014 Compare DNS answers

Look up `github.com` and `example.com`. What addresses do you get? Why might they differ?

<details>
<summary>Show solution</summary>

```powershell
nslookup github.com
nslookup example.com
```

`github.com` resolves to GitHub\u2019s servers. `example.com` resolves to a reserved example domain, often behind a CDN. Addresses differ because different domains point to different infrastructure, and CDNs return different IPs based on location and load.

</details>

### Exercise 2 \u2014 Check a port

Check whether `github.com` accepts connections on ports `443` and `80`.

<details>
<summary>Show solution</summary>

```powershell
Test-NetConnection github.com -Port 443 -InformationLevel Quiet
Test-NetConnection github.com -Port 80 -InformationLevel Quiet
```

`True` means the TCP connection succeeded. Port `80` may still redirect to `443`. A successful TCP connection does not prove the HTTP response is correct.

</details>

### Exercise 3 \u2014 Identify request headers

Fetch `https://httpbin.org/get` and find the `Host`, `User-Agent`, and `method` values.

<details>
<summary>Show solution</summary>

```powershell
curl.exe -s https://httpbin.org/get | python -m json.tool
```

Look at:

```json
"method": "GET",
"headers": {
  "Host": "httpbin.org",
  "User-Agent": "curl/8.14.1"
}
```

The `Host` header tells the server which site you want. `User-Agent` identifies your client.

</details>

### Exercise 4 \u2014 Send JSON and verify the echo

POST `{"title":"Learn HTTP","done":false}` to `https://httpbin.org/post`. Confirm the server received JSON and the correct content type.

<details>
<summary>Show solution</summary>

```powershell
curl.exe -s -X POST https://httpbin.org/post -H "Content-Type: application/json" -d '{"title":"Learn HTTP","done":false}' | python -m json.tool
```

Look for:

```json
"json": {
  "done": false,
  "title": "Learn HTTP"
},
"headers": {
  "Content-Type": "application/json"
}
```

If `json` is empty, the body or `Content-Type` was wrong.

</details>

### Exercise 5 \u2014 Status code scavenger hunt

Request these status codes and record the output: `200`, `201`, `204`, `400`, `401`, `403`, `404`, `500`.

<details>
<summary>Show solution</summary>

```powershell
curl.exe -s -o NUL -w "%{http_code}`n" https://httpbin.org/status/200
curl.exe -s -o NUL -w "%{http_code}`n" https://httpbin.org/status/201
curl.exe -s -o NUL -w "%{http_code}`n" https://httpbin.org/status/204
curl.exe -s -o NUL -w "%{http_code}`n" https://httpbin.org/status/400
curl.exe -s -o NUL -w "%{http_code}`n" https://httpbin.org/status/401
curl.exe -s -o NUL -w "%{http_code}`n" https://httpbin.org/status/403
curl.exe -s -o NUL -w "%{http_code}`n" https://httpbin.org/status/404
curl.exe -s -o NUL -w "%{http_code}`n" https://httpbin.org/status/500
```

Expected: the same code you requested, one per line. The status code is the server\u2019s summary of the result.

</details>

### Exercise 6 \u2014 Follow a redirect chain

Inspect `https://httpbin.org/redirect/1` without following it, then follow `https://httpbin.org/redirect/2`.

<details>
<summary>Show solution</summary>

```powershell
curl.exe -s -I https://httpbin.org/redirect/1
curl.exe -s -L -o NUL -w "%{http_code} %{num_redirects}`n" https://httpbin.org/redirect/2
```

The first shows `302 Found` and a `location` header. The second shows `200 2`: two redirects followed, ending in success.

</details>

### Exercise 7 \u2014 See your own request

Start a local server, request the page, and find the request line in the server log.

<details>
<summary>Show solution</summary>

Terminal 1:

```powershell
cd C:\\Users\\<your-name>\\projects\\backend-journey\\web-lab
python -m http.server 8000 --bind 127.0.0.1
```

Terminal 2:

```powershell
curl.exe -i http://127.0.0.1:8000/
```

In terminal 1, look for:

```text
127.0.0.1 - - [date] "GET / HTTP/1.1" 200 -
```

Stop the server with **Ctrl+C**.

</details>"""

new = """### Exercise 1 \u2014 Compare DNS answers

Look up `github.com` and `example.com`. What addresses do you get? Why might they differ?

<details>
<summary>Show solution</summary>

```bash
nslookup github.com
nslookup example.com
```

| Shell | Command |
|---|---|
| PowerShell | `nslookup github.com` |
| CMD | `nslookup github.com` |
| Git Bash | `nslookup github.com` |

`github.com` resolves to GitHub\u2019s servers. `example.com` resolves to a reserved example domain, often behind a CDN. Addresses differ because different domains point to different infrastructure, and CDNs return different IPs based on location and load.

</details>

### Exercise 2 \u2014 Check a port

Check whether `github.com` accepts connections on ports `443` and `80`.

<details>
<summary>Show solution</summary>

```bash
Test-NetConnection github.com -Port 443 -InformationLevel Quiet
Test-NetConnection github.com -Port 80 -InformationLevel Quiet
```

| Shell | Command |
|---|---|
| PowerShell | `Test-NetConnection github.com -Port 443 -InformationLevel Quiet` |
| CMD | `Test-NetConnection github.com -Port 443 -InformationLevel Quiet` |
| Git Bash | `nc -zv github.com 443` (or `timeout 1 bash -c "cat < /dev/null > /dev/tcp/github.com/443"`) |

`True` means the TCP connection succeeded. Port `80` may still redirect to `443`. A successful TCP connection does not prove the HTTP response is correct.

</details>

### Exercise 3 \u2014 Identify request headers

Fetch `https://httpbin.org/get` and find the `Host`, `User-Agent`, and `method` values.

<details>
<summary>Show solution</summary>

```bash
curl.exe -s https://httpbin.org/get | python -m json.tool
```

| Shell | Command |
|---|---|
| PowerShell | `curl.exe -s https://httpbin.org/get | python -m json.tool` |
| CMD | `curl.exe -s https://httpbin.org/get | python -m json.tool` |
| Git Bash | `curl -s https://httpbin.org/get | python -m json.tool` |

Look at:

```json
"method": "GET",
"headers": {
  "Host": "httpbin.org",
  "User-Agent": "curl/8.14.1"
}
```

The `Host` header tells the server which site you want. `User-Agent` identifies your client.

</details>

### Exercise 4 \u2014 Send JSON and verify the echo

POST `{"title":"Learn HTTP","done":false}` to `https://httpbin.org/post`. Confirm the server received JSON and the correct content type.

<details>
<summary>Show solution</summary>

```bash
curl.exe -s -X POST https://httpbin.org/post -H "Content-Type: application/json" -d '{"title":"Learn HTTP","done":false}' | python -m json.tool
```

| Shell | Command |
|---|---|
| PowerShell | `curl.exe -s -X POST https://httpbin.org/post -H "Content-Type: application/json" -d '{"title":"Learn HTTP","done":false}' | python -m json.tool` |
| CMD | `curl.exe -s -X POST https://httpbin.org/post -H "Content-Type: application/json" -d "{\"title\":\"Learn HTTP\",\"done\":false}" | python -m json.tool` |
| Git Bash | `curl -s -X POST https://httpbin.org/post -H "Content-Type: application/json" -d '{"title":"Learn HTTP","done":false}' | python -m json.tool` |

Look for:

```json
"json": {
  "done": false,
  "title": "Learn HTTP"
},
"headers": {
  "Content-Type": "application/json"
}
```

If `json` is empty, the body or `Content-Type` was wrong.

</details>

### Exercise 5 \u2014 Status code scavenger hunt

Request these status codes and record the output: `200`, `201`, `204`, `400`, `401`, `403`, `404`, `500`.

<details>
<summary>Show solution</summary>

```bash
curl.exe -s -o NUL -w "%{http_code}\n" https://httpbin.org/status/200
curl.exe -s -o NUL -w "%{http_code}\n" https://httpbin.org/status/201
curl.exe -s -o NUL -w "%{http_code}\n" https://httpbin.org/status/204
curl.exe -s -o NUL -w "%{http_code}\n" https://httpbin.org/status/400
curl.exe -s -o NUL -w "%{http_code}\n" https://httpbin.org/status/401
curl.exe -s -o NUL -w "%{http_code}\n" https://httpbin.org/status/403
curl.exe -s -o NUL -w "%{http_code}\n" https://httpbin.org/status/404
curl.exe -s -o NUL -w "%{http_code}\n" https://httpbin.org/status/500
```

| Shell | Command (example for 200) |
|---|---|
| PowerShell | `curl.exe -s -o NUL -w "%{http_code}\`n" https://httpbin.org/status/200` |
| CMD | `curl.exe -s -o NUL -w "%{http_code}\n" https://httpbin.org/status/200` |
| Git Bash | `curl -s -o /dev/null -w "%{http_code}\n" https://httpbin.org/status/200` |

Expected: the same code you requested, one per line. The status code is the server\u2019s summary of the result.

</details>

### Exercise 6 \u2014 Follow a redirect chain

Inspect `https://httpbin.org/redirect/1` without following it, then follow `https://httpbin.org/redirect/2`.

<details>
<summary>Show solution</summary>

```bash
curl.exe -s -I https://httpbin.org/redirect/1
curl.exe -s -L -o NUL -w "%{http_code} %{num_redirects}\n" https://httpbin.org/redirect/2
```

| Shell | Command |
|---|---|
| PowerShell | `curl.exe -s -I https://httpbin.org/redirect/1` / `curl.exe -s -L -o NUL -w "%{http_code} %{num_redirects}\`n" https://httpbin.org/redirect/2` |
| CMD | `curl.exe -s -I https://httpbin.org/redirect/1` / `curl.exe -s -L -o NUL -w "%{http_code} %{num_redirects}\n" https://httpbin.org/redirect/2` |
| Git Bash | `curl -s -I https://httpbin.org/redirect/1` / `curl -s -L -o /dev/null -w "%{http_code} %{num_redirects}\n" https://httpbin.org/redirect/2` |

The first shows `302 Found` and a `location` header. The second shows `200 2`: two redirects followed, ending in success.

</details>

### Exercise 7 \u2014 See your own request

Start a local server, request the page, and find the request line in the server log.

<details>
<summary>Show solution</summary>

Terminal 1:

```bash
python -m http.server 8000 --bind 127.0.0.1
```

| Shell | Command |
|---|---|
| PowerShell | `python -m http.server 8000 --bind 127.0.0.1` |
| CMD | `python -m http.server 8000 --bind 127.0.0.1` |
| Git Bash | `python -m http.server 8000 --bind 127.0.0.1` |

Terminal 2:

```bash
curl.exe -i http://127.0.0.1:8000/
```

| Shell | Command |
|---|---|
| PowerShell | `curl.exe -i http://127.0.0.1:8000/` |
| CMD | `curl.exe -i http://127.0.0.1:8000/` |
| Git Bash | `curl -i http://127.0.0.1:8000/` |

In terminal 1, look for:

```text
127.0.0.1 - - [date] "GET / HTTP/1.1" 200 -
```

Stop the server with **Ctrl+C**.

</details>"""

if old in content:
    content = content.replace(old, new)
    with open('F:/Backend Development with Fast API/book/01-web-fundamentals.md', 'w', encoding='utf-8') as f:
        f.write(content)
    print('Replacement successful')
else:
    print('Old string not found')
    # Find the actual content
    idx = content.find('### Exercise 1')
    if idx >= 0:
        print(repr(content[idx:idx+3000]))