bind aes_axi4l aes_axi4l_sva u_axi_sva (.*);
bind aes_dbg_mon aes_dbg_mon_sva #(.DEPTH(DEPTH), .AW(AW)) u_dbg_sva (.*);
