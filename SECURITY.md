# Privacy and safety

## What we promise
- Uploads and results are deleted after 30 minutes. They are kept in a temporary folder and are gone if the server restarts. The Sprite stays awake until an upload is deleted.
- Each result has a random address. There is no list of files.
- No key is on the Sprite. Box calls go through the Sprites gateway, which adds the credential.
- The agent never changes or deletes your original in Box.
- The public page shows counts from Box, never file names.

## How files are handled
- Only .docx, .pptx and .pdf, up to 10 MB, 150 MB unpacked. XML with a DOCTYPE is refused.
- Macros are off and linked content is blocked.
- LibreOffice runs without a network where the system allows it. `/api/status` shows this as `offline`.
- One file at a time, 60 seconds each, 40 per hour from one visitor, 300 per hour in total.

## What can still be learned
- Anyone with a result link can open it until it is deleted.
- The limit per visitor can be faked by calling the Sprite directly. The total limit cannot.
- Cloudflare, Fly.io and Box can see what passes through them, as with any host.

## Not checked
- No outside security review.
- LibreOffice reads untrusted files. A flaw in it could affect the Sprite, which holds no keys but could reach the connector.
