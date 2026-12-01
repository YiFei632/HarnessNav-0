#!/usr/bin/env python3
"""Small local GroundingDINO HTTP service for the Python-3.10 vector env."""
import argparse, base64, io, json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import numpy as np
from PIL import Image
from vector_os_nano.perception.grounding_dino_native import NativeGroundingDinoDetector

detector = None

class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        global detector
        length = int(self.headers.get('Content-Length', '0'))
        payload = json.loads(self.rfile.read(length) or b'{}')
        if self.path == '/health':
            result = {'ok': True, 'loaded': detector is not None}
        elif self.path == '/detect':
            result = self._detect(payload)
        else:
            self.send_error(404); return
        body = json.dumps(result).encode(); self.send_response(200)
        self.send_header('Content-Type','application/json'); self.send_header('Content-Length',str(len(body))); self.end_headers(); self.wfile.write(body)
    def _detect(self, payload):
        global detector
        raw = base64.b64decode(payload['rgb_png'])
        rgb = np.asarray(Image.open(io.BytesIO(raw)).convert('RGB'), dtype=np.uint8)
        values = detector.detect(rgb, str(payload.get('query', 'object')))
        return {'detections': [v.to_dict() if hasattr(v, 'to_dict') else {'bbox': list(v.bbox), 'confidence': float(v.confidence), 'label': str(v.label)} for v in values]}
    def log_message(self, *args): pass

def main():
    global detector
    p=argparse.ArgumentParser(); p.add_argument('--repository', required=True); p.add_argument('--checkpoint', required=True); p.add_argument('--config', required=True); p.add_argument('--device', default='cuda'); p.add_argument('--port', type=int, default=7805); a=p.parse_args()
    detector=NativeGroundingDinoDetector(repository=a.repository, checkpoint=a.checkpoint, config=a.config, device=a.device)
    detector._ensure_loaded()
    ThreadingHTTPServer(('127.0.0.1', a.port), Handler).serve_forever()
if __name__ == '__main__': main()
