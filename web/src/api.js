const read = async (response) => {
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw Object.assign(new Error(data.error || "Something went wrong. Try again."), { status: response.status });
  return data;
};
const call = (...args) => fetch(...args).catch(() => { throw new Error("No connection. Check your internet and try again."); }).then(read);

export function sendFile(file) {
  if (!/\.(docx|pptx|pdf)$/i.test(file.name)) return Promise.reject(new Error("Send a Word file (.docx), slides (.pptx) or a PDF."));
  if (file.size > 10 * 1024 * 1024) return Promise.reject(new Error("This file is over 10 MB."));
  return call("/api/check", { method: "POST", body: file, headers: { "X-File-Name": encodeURIComponent(file.name) } });
}
export const sendSample = (name) => call(`/api/sample/${name}`, { method: "POST" });
export const getCheck = (id) => call(`/api/check/${id}`);
export const getStatus = () => call("/api/status");
