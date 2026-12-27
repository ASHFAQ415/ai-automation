import os
import subprocess
import time

repo_root = r"D:\New folder (3)\ai automation"
md_path = os.path.join(repo_root, "FALTU_PROJECT_DOCUMENTARY.md")
docx_path = os.path.join(repo_root, "FALTU_Documentary.docx")
html_path = os.path.join(repo_root, "FALTU_Documentary.html")
pdf_path = os.path.join(repo_root, "FALTU_Documentary.pdf")
pandoc_exe = r"C:\Users\MOHD ASHFAQ\AppData\Local\Pandoc\pandoc.exe"
chrome_exe = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

print(f"Step 1: Generating DOCX with Pandoc...")
cmd_docx = [pandoc_exe, md_path, "-o", docx_path]
subprocess.run(cmd_docx, check=True)
print(f"  -> Generated {docx_path} ({os.path.getsize(docx_path)} bytes)")

print(f"Step 2: Generating HTML with Pandoc...")
cmd_html = [pandoc_exe, md_path, "-s", "--toc", "--metadata", "title=F.A.L.T.U Project Documentary", "-o", html_path]
subprocess.run(cmd_html, check=True)

with open(html_path, "r", encoding="utf-8") as f:
    html_content = f.read()

# Enhance HTML with GitHub-like styles and Mermaid rendering
html_content = html_content.replace('<pre class="mermaid"><code>', '<pre class="mermaid">')
html_content = html_content.replace('</code></pre>', '</pre>')

mermaid_head = """
<script src="https://cdn.jsdelivr.net/npm/mermaid@10/dist/mermaid.min.js"></script>
<script>
document.addEventListener("DOMContentLoaded", function() {
    mermaid.initialize({ startOnLoad: true, theme: 'neutral' });
});
</script>
<style>
body {
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif;
    line-height: 1.6;
    max-width: 960px;
    margin: 40px auto;
    padding: 0 30px;
    color: #24292f;
    background-color: #ffffff;
}
h1, h2, h3, h4, h5, h6 {
    margin-top: 24px;
    margin-bottom: 16px;
    font-weight: 600;
    line-height: 1.25;
    color: #0d1117;
}
h1 { font-size: 2em; border-bottom: 1px solid #d0d7de; padding-bottom: 0.3em; }
h2 { font-size: 1.5em; border-bottom: 1px solid #d0d7de; padding-bottom: 0.3em; }
table {
    border-collapse: collapse;
    width: 100%;
    margin: 20px 0;
    display: table;
}
th, td {
    border: 1px solid #d0d7de;
    padding: 8px 14px;
    text-align: left;
}
th {
    background-color: #f6f8fa;
    font-weight: 600;
}
tr:nth-child(even) {
    background-color: #fbfcfd;
}
pre {
    background: #f6f8fa;
    padding: 14px;
    border-radius: 6px;
    border: 1px solid #e1e4e8;
    overflow-x: auto;
    font-size: 85%;
}
code {
    background: #f6f8fa;
    padding: 2px 6px;
    border-radius: 4px;
    font-family: ui-monospace, SFMono-Regular, SF Mono, Menlo, Consolas, monospace;
    font-size: 85%;
}
blockquote {
    border-left: 4px solid #0969da;
    color: #57606a;
    padding: 4px 16px;
    margin: 16px 0;
    background: #f6f8fa;
    border-radius: 0 4px 4px 0;
}
.mermaid {
    text-align: center;
    margin: 24px 0;
    background: #ffffff;
    padding: 10px;
    border: 1px solid #e1e4e8;
    border-radius: 6px;
}
@media print {
    body { max-width: 100%; margin: 12mm; padding: 0; }
    .mermaid, table, pre { page-break-inside: avoid; }
    h1, h2, h3 { page-break-after: avoid; }
}
</style>
"""

html_content = html_content.replace("</head>", f"{mermaid_head}</head>")

with open(html_path, "w", encoding="utf-8") as f:
    f.write(html_content)
print(f"  -> Generated enhanced HTML at {html_path}")

print(f"Step 3: Rendering PDF via Headless Chrome with diagrams...")
cmd_pdf = [
    chrome_exe,
    "--headless=new",
    "--disable-gpu",
    "--no-pdf-header-footer",
    "--virtual-time-budget=6000",
    "--run-all-compositor-stages-before-draw",
    f"--print-to-pdf={pdf_path}",
    html_path,
]
subprocess.run(cmd_pdf, check=True)
if os.path.exists(pdf_path):
    print(f"  -> Generated PDF at {pdf_path} ({os.path.getsize(pdf_path)} bytes)")
print("Done! Both DOCX and PDF are generated successfully.")

