"""Inspect real server-rendered landing markup without a browser or new dependencies."""

from __future__ import annotations

from dataclasses import dataclass, field
from html.parser import HTMLParser
import json
import subprocess

import pytest

from tests.node_ts import FRONTEND, NODE, TYPESCRIPT

_RENDER = r"""
const fs = require('node:fs'), path = require('node:path');
const root = process.argv[1], ts = require(path.join(root, 'node_modules/typescript'));
const React = require(path.join(root, 'node_modules/react'));
const server = require(path.join(root, 'node_modules/react-dom/server'));
const cache = new Map();
function load(file) {
  if (file.endsWith('.css')) return {default:new Proxy({}, {get:(_,key)=>String(key)})};
  if (/\.(svg|png)$/.test(file)) return {default:{src:'/art/'+path.basename(file)}};
  if (cache.has(file)) return cache.get(file).exports;
  const mod={exports:{}}; cache.set(file,mod);
  const code=ts.transpileModule(fs.readFileSync(file,'utf8'),{compilerOptions:{
    module:ts.ModuleKind.CommonJS,target:ts.ScriptTarget.ES2022,jsx:ts.JsxEmit.ReactJSX,
  }}).outputText;
  const localRequire=spec=>{
    if (!spec.startsWith('.')&&!spec.startsWith('@/')) return require(path.join(root,'node_modules',spec));
    const base=spec.startsWith('@/')?path.join(root,'src',spec.slice(2)):path.resolve(path.dirname(file),spec);
    if (/\.(css|svg|png)$/.test(base)) return load(base);
    for (const tail of ['.ts','.tsx','/index.ts']) if(fs.existsSync(base+tail))return load(base+tail);
    throw Error('Unresolved import: '+spec);
  };
  new Function('module','exports','require',code)(mod,mod.exports,localRequire);
  return mod.exports;
}
const input=JSON.parse(fs.readFileSync(0,'utf8'));
const component=load(path.join(root,'src',input.module))[input.exportName];
process.stdout.write(server.renderToStaticMarkup(React.createElement(component,input.props)));
"""


@dataclass
class Element:
    tag: str
    attrs: dict[str, str | None] = field(default_factory=dict)
    children: list[Element | str] = field(default_factory=list)

    @property
    def text(self) -> str:
        return " ".join(
            "".join(c.text if isinstance(c, Element) else c for c in self.children).split()
        )

    def find_all(self, tag: str | None = None, **attrs: str | None) -> list[Element]:
        found = []
        if (tag is None or self.tag == tag) and all(
            k in self.attrs and (v is None or self.attrs[k] == v) for k, v in attrs.items()
        ):
            found.append(self)
        for child in self.children:
            if isinstance(child, Element):
                found.extend(child.find_all(tag, **attrs))
        return found


class _Markup(HTMLParser):
    VOID = {
        "area",
        "base",
        "br",
        "col",
        "embed",
        "hr",
        "img",
        "input",
        "link",
        "meta",
        "param",
        "source",
        "track",
        "wbr",
    }

    def __init__(self, markup: str):
        super().__init__()
        self.root = Element("root")
        self.stack = [self.root]
        self.feed(markup)

    def handle_starttag(self, tag, attrs):
        node = Element(tag, dict(attrs))
        self.stack[-1].children.append(node)
        if tag not in self.VOID:
            self.stack.append(node)

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, 0, -1):
            if self.stack[i].tag == tag:
                del self.stack[i:]
                break

    def handle_data(self, data):
        self.stack[-1].children.append(data)


def render(module: str, props: dict | None = None, export_name: str = "default") -> Element:
    if NODE is None or not TYPESCRIPT.is_dir():
        pytest.skip("needs node and the frontend's TypeScript")
    result = subprocess.run(
        [NODE, "-e", _RENDER, str(FRONTEND)],
        input=json.dumps({"module": module, "props": props or {}, "exportName": export_name}),
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert result.returncode == 0, result.stderr
    return _Markup(result.stdout).root
