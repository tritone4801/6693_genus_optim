bind aes_axi4l    aes_axi4l_sva    u_axi_sva (.*);
bind aes_dbg_mon  aes_dbg_mon_sva #(.DEPTH(DEPTH), .AW(AW)) u_dbg_sva (.*);
bind aes_jtag_dap aes_jtag_dap_sva u_dap_sva (.*);
bind aes_apb_arb  aes_apb_arb_sva  u_arb_sva (.*);
bind aes_cti      aes_cti_sva      u_cti_sva (.*);
