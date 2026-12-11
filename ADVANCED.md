# Advanced runtime development preview

[![Open in Colab](https://img.shields.io/badge/Colab-open-F9AB00)](https://colab.research.google.com/github/uniqueopensource/unique-interface/blob/00bad5fa41aeb51828a881c8ece528ededd52b90/examples/Advanced.ipynb) [![Open in Jupyter](https://img.shields.io/badge/Jupyter-open-F37626)](https://mybinder.org/v2/gh/uniqueopensource/unique-interface/00bad5fa41aeb51828a881c8ece528ededd52b90?urlpath=lab%2Ftree%2Fexamples%2FAdvanced.ipynb) [![Open in VS Code](https://img.shields.io/badge/VS_Code-open-007ACC)](https://vscode.dev/github/uniqueopensource/unique-interface/blob/00bad5fa41aeb51828a881c8ece528ededd52b90/examples/Advanced.ipynb)

Install the development branch into a new virtual environment. The published 0.1.6 release has the earlier function and notebook APIs.

```sh
python -m pip install 'unique-interface[server,mcp,rtc] @ git+https://github.com/uniqueopensource/unique-interface.git@feature/advanced-runtime'
```

## A queued counter

Save this as `app.py`. Run `unique-interface serve app:app --reload` and open the printed address. Each open tab has its own counter. Browser State holds JSON-compatible, client-visible data for that tab; use a server-side store for confidential or persistent records.

```python
import unique_interface as ui

with ui.Blocks("Counter") as demo:
    counter = ui.State(0)
    message = ui.Alert("Current count")
    increment = ui.Button("Add one").click(lambda n: n + 1, counter, counter)
    increment.success(lambda n: f"Count {n}", counter, message)

app = ui.create_app(demo, workers=2, capacity=16)
```

`.then()` runs after the parent finishes, including after failure. `.success()` runs after successful completion. Use `demo.load(fn, inputs, outputs)` and `demo.every(seconds, fn, inputs, outputs)` for startup and timer events. Return `ui.update(visible=False)` to hide a component. A `Dynamic()` output accepts nested dictionaries with a type of group, heading, paragraph, list, item or code and optional text and children.

## Jobs, streams and feedback

The ASGI browser UI submits a job, displays queue position and progress, and offers cancellation. Queued callbacks can yield successive outputs, including `Upload(name, mime, data)` for audio, images and video. Polling shows the latest result; use WebRTC for continuous real-time tracks. A running callback checks cancellation when it yields or calls `ui.progress(fraction, message)`. A blocking third-party call can finish before cancellation takes effect.

| Endpoint | Operation |
| --- | --- |
| POST jobs | Send event and inputs. Keep the returned job ID private. |
| GET jobs/ID | Read status, position, progress, revision and latest outputs. |
| DELETE jobs/ID | Cancel a waiting job or signal its running callback. |
| POST batch/EVENT | Submit up to 64 argument lists in a batch. |
| POST api/EVENT | Make a synchronous JSON request. |

Register `demo.batch("predict", fn)` for vectorized processing. The function receives one list per input field and returns one result per input row. Without a registered batch function the server processes rows individually.

Set `feedback_file="feedback.jsonl"` to let visitors flag outputs. `dataset_file="examples.jsonl"` records callback inputs and outputs; enable it only when you intend to collect those data. `analytics=True` exposes aggregate event counts at `stats`. API recording is a browser control: start recording, run callbacks, and download the request list. There is no central telemetry service.

## Components and customization

- `multimodal_chat(reply)` builds a Blocks chat with editable user messages and attachments. The callback receives a dictionary with text and files, plus earlier messages. It may return a string or a dictionary containing content, media (an Upload) and tool metadata. The transcript supports headings, lists, code, emphasis and HTTP(S) links.
- `Sketchpad` and `ImageEditor` accept drawing input. `Webcam` captures a still image. Return a list of image Upload objects for `Gallery`, a PDF Upload for `PDF`, or an image with pixel-space boxes (x, y, width, height, label) for `AnnotatedImage`.
- `Model3D` renders indexed vertices and faces as a rotatable wireframe. `Map` plots latitude/longitude/label triples on a coordinate grid. `HighlightedText` accepts text/label pairs. `Figure` accepts native Matplotlib, Plotly and Bokeh figures; install the plotting library you use.
- `HTML` displays sandboxed markup. `Widget(html)` hosts an isolated custom widget document. Scaffold a pip-installable project with `unique-interface widget my_widget ./my-widget`. Build and publish that project using the normal Python packaging tools.
- `ui.theme_builder()` creates a visual color editor. Pass its colors with `theme=ui.Theme(...)` or supply author-controlled `css=` and `javascript=` when creating the ASGI app. Use `translations={"fr": {"Run": "Exécuter"}}` for static interface captions. `ui.multipage({"sales": sales_demo, "chat": chat_demo})` mounts function apps at distinct routes linked from an index.
- `ui.editor(assist)` provides a source editor. Your callback accepts current source and an instruction, calls your model and returns suggested source. The suggestion stays editable. The server does not execute generated source.

## Servers and deployment

Use `ui.mount_fastapi(parent_app, demo, path="/tools")` for an existing FastAPI application. The returned child exposes an async shutdown hook at `child.state.close()`; call it in your parent's lifespan when using jobs or WebRTC. For endpoints alone, use `create_app(demo, backend_only=True)`.

Use `auth=(username,password)` for HTTP Basic auth over an HTTPS reverse proxy. For OAuth login use an OpenID Connect provider with `oidc=dict(metadata_url=..., redirect_uri=..., client_id=..., client_secret=..., session_secret=...)`. Register the app's HTTPS callback URL ending in `/callback`. Provide an optional `allow(userinfo)` callback to limit access. Keep credentials in deployment secrets.

For WebRTC install the rtc extra and pass `on_frame=transform` to create_app. The callable takes (kind, decoded_frame) and returns an audio/video frame or None for passthrough. Camera and microphone access require browser permission and a secure context. Connectivity across networks depends on the ICE configuration.

Use `ui.mcp_server(demo).run()` for a stdio MCP tool server and `await ui.call_mcp(command,args,tool,arguments)` from a client. Execute only trusted local MCP server commands. `from_openapi(document, handlers)` binds operation IDs from inline JSON-object request schemas to your own callables. Parameterized operations and schema references need adaptation.

Deploy a prepared Docker Space with `unique-interface deploy ORG/SPACE ./space` using the cloud extra and your Hugging Face credentials. The command uploads Dockerfile, app.py, README.md and requirements.txt. Hugging Face manages the SDK picker. For browser-only execution, export an HTML file with `ui.export_lite("app.html", source="def add(a,b): return a+b", function="add")`. The worker loads Pyodide from a CDN, takes JSON arguments and returns JSON. Native dependencies must be compatible with Pyodide.
