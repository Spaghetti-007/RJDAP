import unittest
from unittest.mock import patch
from rjdap.protocol.messages import MessageType as M, create_message, decode_message
from rjdap.protocol.header import ProtocolError
from rjdap.protocol.constants import HEADER_SIZE
from rjdap.server import RJDAPServer
from rjdap.protocol.fragments import encode_packets, FragmentAssembler

class ProtocolTests(unittest.TestCase):
    def test_header_roundtrip(self):
        packet=create_message(M.TASK_RESULT,1000,4,5,b'{"result":1000000}')
        kind,h,payload=decode_message(packet)
        self.assertEqual(HEADER_SIZE,15)
        self.assertEqual((kind,h["task_id"],h["worker_id"],h["attempt_num"],payload),
                         (M.TASK_RESULT,1000,4,5,b'{"result":1000000}'))
    def test_corruption(self):
        packet=create_message(M.TASK_RESULT,1,1,1,b"x")
        with self.assertRaises(ProtocolError): decode_message(packet[:-1]+b"y")
    def test_oversize(self):
        with self.assertRaises(ValueError): create_message(M.TASK_RESULT,payload=b"x"*498)
    def test_fragment_reordering(self):
        payload=b'{"data":"'+b'x'*1300+b'"}'
        packets=encode_packets(M.TASK_RESULT,1,1,1,payload)
        self.assertTrue(all(len(p)<=512 for p in packets))
        assembler=FragmentAssembler()
        for packet in [packets[2],packets[2],packets[0],packets[1]]:
            kind,h,part=decode_message(packet)
            result=assembler.accept(kind,h,part,('127.0.0.1',5000))
        self.assertEqual(result,payload)
    def test_short(self):
        with self.assertRaises(ProtocolError): decode_message(b"x")
    @patch("rjdap.server.log_packet", return_value=None)
    def test_at_most_once_and_stale_attempt(self, _log):
        server=RJDAPServer(port=0)
        try:
            address=("127.0.0.1",65500)
            server.workers[1]=address
            server.issued[7]={(1,1)}
            server.send=lambda *args: None
            packet=create_message(M.TASK_RESULT,7,1,1,b'{"result":49}')
            server.handle(packet,address)
            server.handle(packet,address)
            server.handle(create_message(M.TASK_RESULT,7,1,2,b'{"result":49}'),address)
            self.assertEqual(server.results,{7:49})
            self.assertEqual(server.duplicates,1)
        finally: server.socket.close()
if __name__=="__main__": unittest.main()
