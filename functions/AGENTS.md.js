// يمنع نشر AGENTS.md على الموقع العام: أي طلب لـ /AGENTS.md يرجّع 404.
export function onRequest() {
  return new Response("404 Not Found", {
    status: 404,
    headers: {
      "content-type": "text/plain; charset=utf-8",
      "x-robots-tag": "noindex",
    },
  });
}
