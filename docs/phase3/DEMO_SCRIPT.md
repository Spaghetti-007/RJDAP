# RJDAP Phase 3 - Final demo recording plan (7-9 minutes)

Record your own screen and narration, using the actual repository and packet traces.
Do not reuse the Phase 1 video as the final video.

1. 0:00-0:45 - Introduce the problem, UDP, 1,000 integer-square tasks and four workers.
2. 0:45-2:00 - Open rjdap/protocol/constants.py and rjdap/protocol/header.py. Explain the 15-byte format,
   network order, field widths, CRC32, and 512-byte cap.
3. 2:00-3:30 - Open rjdap/server.py and rjdap/worker.py. Explain registration,
   heartbeats, 200 ms reassignment, 350 ms ACK retry, five-attempt cap, and the
   result dictionary keyed by Task_ID. Explain that computation may repeat.
4. 3:30-5:00 - Run python run_experiments.py --scenario crash --runs 1.
   Show the actual hard-kill flag, completed count and reassignment count.
5. 5:00-6:30 - Open a real loss-scenario traffic.pcap in Wireshark. Use
   udp.port == 5000 and inspect the UDP payload. Compare repeated TASK_RESULT
   (type 04) for the same task and the returned ACK_RESULT (type 05).
6. 6:30-7:45 - Show both Windows and Linux five-run summaries and charts. Explain why loss
   and server-outbound delay change completion time and retransmissions.
7. 7:45-8:30 - Show the verified Linux kernel netem results (20/20); explain software vs kernel impairment,
   finite retries, in-memory state, fragmentation bound and limitations.

Upload the finished recording to a team-controlled service and set access to
"anyone with the link can view". Test the public link, then replace the pending
Final Demo Video line in README.txt. Submit only the link in the README.
