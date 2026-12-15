"""A tiny fake HL7 receiver for recordings: MLLP framing, answers every message with an ACK (AA).
usage: mllp.py PORT   (set REJECT=1 to answer AE, application error)"""
import os, socketserver, sys, time
SB, EB, CR = b"\x0b", b"\x1c", b"\r"
class H(socketserver.BaseRequestHandler):
    def handle(self):
        buf = b""
        while True:
            d = self.request.recv(65536)
            if not d: return
            buf += d
            if EB + CR in buf:
                msg = buf.split(SB)[-1].split(EB + CR)[0].decode("latin-1")
                segs = msg.replace("\n", "\r").split("\r"); msh = segs[0].split("|")
                f = lambda i: msh[i] if len(msh) > i else ""
                code = "AE" if os.environ.get("REJECT") else "AA"
                ack = (f"MSH|^~\\&|{f(5)}|{f(6)}|{f(3)}|{f(4)}|{time.strftime('%Y%m%d%H%M%S')}||ACK^{f(8).split('^')[-1] if '^' in f(8) else ''}|{f(9)}A|P|2.5\r"
                       f"MSA|{code}|{f(9)}" + ("|Demo receiver: message accepted" if code == "AA" else "|Demo receiver: rejected") + "\r")
                self.request.sendall(SB + ack.encode("latin-1") + EB + CR); buf = b""
socketserver.ThreadingTCPServer.allow_reuse_address = True
socketserver.ThreadingTCPServer(("127.0.0.1", int(sys.argv[1])), H).serve_forever()
