// Verilated -*- C++ -*-
// DESCRIPTION: Verilator output: Design implementation internals
// See Vtb_sha256_public.h for the primary calling header

#include "Vtb_sha256_public__pch.h"

void Vtb_sha256_public___024root___timing_ready(Vtb_sha256_public___024root* vlSelf);

VL_ATTR_COLD void Vtb_sha256_public___024root___eval_static(Vtb_sha256_public___024root* vlSelf) {
    VL_DEBUG_IF(VL_DBG_MSGF("+    Vtb_sha256_public___024root___eval_static\n"); );
    Vtb_sha256_public__Syms* const __restrict vlSymsp VL_ATTR_UNUSED = vlSelf->vlSymsp;
    auto& vlSelfRef = std::ref(*vlSelf).get();
    // Body
    {
        // Inlined CFunc: _eval_static__TOP
        IData/*31:0*/ __Vinline_0__eval_static__TOP_tb_sha256_public__DOT__dut__DOT__core__DOT__t1_logic__DOT__sum1;
        __Vinline_0__eval_static__TOP_tb_sha256_public__DOT__dut__DOT__core__DOT__t1_logic__DOT__sum1 = 0;
        IData/*31:0*/ __Vinline_0__eval_static__TOP_tb_sha256_public__DOT__dut__DOT__core__DOT__t1_logic__DOT__ch;
        __Vinline_0__eval_static__TOP_tb_sha256_public__DOT__dut__DOT__core__DOT__t1_logic__DOT__ch = 0;
        IData/*31:0*/ __Vinline_0__eval_static__TOP_tb_sha256_public__DOT__dut__DOT__core__DOT__t2_logic__DOT__sum0;
        __Vinline_0__eval_static__TOP_tb_sha256_public__DOT__dut__DOT__core__DOT__t2_logic__DOT__sum0 = 0;
        IData/*31:0*/ __Vinline_0__eval_static__TOP_tb_sha256_public__DOT__dut__DOT__core__DOT__t2_logic__DOT__maj;
        __Vinline_0__eval_static__TOP_tb_sha256_public__DOT__dut__DOT__core__DOT__t2_logic__DOT__maj = 0;
        IData/*31:0*/ __Vinline_0__eval_static__TOP_tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem_update_logic__DOT__w_0;
        __Vinline_0__eval_static__TOP_tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem_update_logic__DOT__w_0 = 0;
        IData/*31:0*/ __Vinline_0__eval_static__TOP_tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem_update_logic__DOT__w_1;
        __Vinline_0__eval_static__TOP_tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem_update_logic__DOT__w_1 = 0;
        IData/*31:0*/ __Vinline_0__eval_static__TOP_tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem_update_logic__DOT__w_9;
        __Vinline_0__eval_static__TOP_tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem_update_logic__DOT__w_9 = 0;
        IData/*31:0*/ __Vinline_0__eval_static__TOP_tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem_update_logic__DOT__w_14;
        __Vinline_0__eval_static__TOP_tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem_update_logic__DOT__w_14 = 0;
        IData/*31:0*/ __Vinline_0__eval_static__TOP_tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem_update_logic__DOT__d0;
        __Vinline_0__eval_static__TOP_tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem_update_logic__DOT__d0 = 0;
        IData/*31:0*/ __Vinline_0__eval_static__TOP_tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem_update_logic__DOT__d1;
        __Vinline_0__eval_static__TOP_tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem_update_logic__DOT__d1 = 0;
        vlSelfRef.tb_sha256_public__DOT__clk = 0U;
        vlSelfRef.tb_sha256_public__DOT__reset_n = 1U;
        vlSelfRef.tb_sha256_public__DOT__cs = 0U;
        vlSelfRef.tb_sha256_public__DOT__we = 0U;
        vlSelfRef.tb_sha256_public__DOT__address = 0U;
        vlSelfRef.tb_sha256_public__DOT__write_data = 0U;
        vlSelfRef.tb_sha256_public__DOT__cycles = 0U;
        vlSelfRef.tb_sha256_public__DOT__case_start = 0U;
        vlSelfRef.tb_sha256_public__DOT__current_case = 0xffffffffU;
        vlSelfRef.tb_sha256_public__DOT__total_cases = 0U;
        vlSelfRef.tb_sha256_public__DOT__completed_cases = 0U;
        vlSelfRef.tb_sha256_public__DOT__completed_blocks = 0U;
        vlSelfRef.tb_sha256_public__DOT__protocol_count = 0U;
        __Vinline_0__eval_static__TOP_tb_sha256_public__DOT__dut__DOT__core__DOT__t1_logic__DOT__sum1 = 0;
        __Vinline_0__eval_static__TOP_tb_sha256_public__DOT__dut__DOT__core__DOT__t1_logic__DOT__ch = 0;
        __Vinline_0__eval_static__TOP_tb_sha256_public__DOT__dut__DOT__core__DOT__t2_logic__DOT__sum0 = 0;
        __Vinline_0__eval_static__TOP_tb_sha256_public__DOT__dut__DOT__core__DOT__t2_logic__DOT__maj = 0;
        __Vinline_0__eval_static__TOP_tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem_update_logic__DOT__w_0 = 0;
        __Vinline_0__eval_static__TOP_tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem_update_logic__DOT__w_1 = 0;
        __Vinline_0__eval_static__TOP_tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem_update_logic__DOT__w_9 = 0;
        __Vinline_0__eval_static__TOP_tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem_update_logic__DOT__w_14 = 0;
        __Vinline_0__eval_static__TOP_tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem_update_logic__DOT__d0 = 0;
        __Vinline_0__eval_static__TOP_tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem_update_logic__DOT__d1 = 0;
    }
    vlSelfRef.__Vtrigprevexpr___TOP__tb_sha256_public__DOT__clk__0 = 0U;
    vlSelfRef.__Vtrigprevexpr___TOP__tb_sha256_public__DOT__reset_n__0 = 1U;
    Vtb_sha256_public___024root___timing_ready(vlSelf);
    do {
        vlSelfRef.__VactTriggeredAcc[vlSelfRef.__Vi] 
            = vlSelfRef.__VactTriggered[vlSelfRef.__Vi];
        vlSelfRef.__Vi = ((IData)(1U) + vlSelfRef.__Vi);
    } while ((0U >= vlSelfRef.__Vi));
}

VL_ATTR_COLD void Vtb_sha256_public___024root___eval_final(Vtb_sha256_public___024root* vlSelf) {
    VL_DEBUG_IF(VL_DBG_MSGF("+    Vtb_sha256_public___024root___eval_final\n"); );
    Vtb_sha256_public__Syms* const __restrict vlSymsp VL_ATTR_UNUSED = vlSelf->vlSymsp;
    auto& vlSelfRef = std::ref(*vlSelf).get();
}

#ifdef VL_DEBUG
VL_ATTR_COLD void Vtb_sha256_public___024root___dump_triggers__stl(const VlUnpacked<QData/*63:0*/, 1> &triggers, const std::string &tag);
#endif  // VL_DEBUG
VL_ATTR_COLD bool Vtb_sha256_public___024root___eval_phase__stl(Vtb_sha256_public___024root* vlSelf);

VL_ATTR_COLD void Vtb_sha256_public___024root___eval_settle(Vtb_sha256_public___024root* vlSelf) {
    VL_DEBUG_IF(VL_DBG_MSGF("+    Vtb_sha256_public___024root___eval_settle\n"); );
    Vtb_sha256_public__Syms* const __restrict vlSymsp VL_ATTR_UNUSED = vlSelf->vlSymsp;
    auto& vlSelfRef = std::ref(*vlSelf).get();
    // Locals
    IData/*31:0*/ __VstlIterCount;
    // Body
    __VstlIterCount = 0U;
    vlSelfRef.__VstlFirstIteration = 1U;
    do {
        if (VL_UNLIKELY(((0x00002710U < __VstlIterCount)))) {
#ifdef VL_DEBUG
            Vtb_sha256_public___024root___dump_triggers__stl(vlSelfRef.__VstlTriggered, "stl"s);
#endif
            VL_FATAL_MT("/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 3, "", "DIDNOTCONVERGE: Settle region did not converge after '--converge-limit' of 10000 tries");
        }
        __VstlIterCount = ((IData)(1U) + __VstlIterCount);
        vlSelfRef.__VstlPhaseResult = Vtb_sha256_public___024root___eval_phase__stl(vlSelf);
        vlSelfRef.__VstlFirstIteration = 0U;
    } while (vlSelfRef.__VstlPhaseResult);
}

VL_ATTR_COLD bool Vtb_sha256_public___024root___trigger_anySet__stl(const VlUnpacked<QData/*63:0*/, 1> &in);

#ifdef VL_DEBUG
VL_ATTR_COLD void Vtb_sha256_public___024root___dump_triggers__stl(const VlUnpacked<QData/*63:0*/, 1> &triggers, const std::string &tag) {
    VL_DEBUG_IF(VL_DBG_MSGF("+    Vtb_sha256_public___024root___dump_triggers__stl\n"); );
    // Body
    if ((1U & (~ (IData)(Vtb_sha256_public___024root___trigger_anySet__stl(triggers))))) {
        VL_DBG_MSGS("         No '" + tag + "' region triggers active\n");
    }
    if ((1U & (IData)(triggers[0U]))) {
        VL_DBG_MSGS("         '" + tag + "' region trigger index 0 is active: Internal 'stl' trigger - first iteration\n");
    }
}
#endif  // VL_DEBUG

VL_ATTR_COLD bool Vtb_sha256_public___024root___trigger_anySet__stl(const VlUnpacked<QData/*63:0*/, 1> &in) {
    VL_DEBUG_IF(VL_DBG_MSGF("+    Vtb_sha256_public___024root___trigger_anySet__stl\n"); );
    // Locals
    IData/*31:0*/ n;
    // Body
    n = 0U;
    do {
        if (in[n]) {
            return (1U);
        }
        n = ((IData)(1U) + n);
    } while ((1U > n));
    return (0U);
}

extern const VlUnpacked<IData/*31:0*/, 64> Vtb_sha256_public__ConstPool__TABLE_he7ba5b37_0;

VL_ATTR_COLD void Vtb_sha256_public___024root___stl_sequent__TOP__0(Vtb_sha256_public___024root* vlSelf) {
    VL_DEBUG_IF(VL_DBG_MSGF("+    Vtb_sha256_public___024root___stl_sequent__TOP__0\n"); );
    Vtb_sha256_public__Syms* const __restrict vlSymsp VL_ATTR_UNUSED = vlSelf->vlSymsp;
    auto& vlSelfRef = std::ref(*vlSelf).get();
    // Locals
    VlWide<16>/*511:0*/ tb_sha256_public__DOT__dut__DOT__core_block;
    VL_ZERO_W(512, tb_sha256_public__DOT__dut__DOT__core_block);
    CData/*0:0*/ tb_sha256_public__DOT__dut__DOT__core__DOT__t_ctr_inc;
    tb_sha256_public__DOT__dut__DOT__core__DOT__t_ctr_inc = 0;
    CData/*0:0*/ tb_sha256_public__DOT__dut__DOT__core__DOT__t_ctr_rst;
    tb_sha256_public__DOT__dut__DOT__core__DOT__t_ctr_rst = 0;
    CData/*0:0*/ tb_sha256_public__DOT__dut__DOT__core__DOT__digest_init;
    tb_sha256_public__DOT__dut__DOT__core__DOT__digest_init = 0;
    CData/*0:0*/ tb_sha256_public__DOT__dut__DOT__core__DOT__digest_update;
    tb_sha256_public__DOT__dut__DOT__core__DOT__digest_update = 0;
    CData/*0:0*/ tb_sha256_public__DOT__dut__DOT__core__DOT__state_init;
    tb_sha256_public__DOT__dut__DOT__core__DOT__state_init = 0;
    CData/*0:0*/ tb_sha256_public__DOT__dut__DOT__core__DOT__state_update;
    tb_sha256_public__DOT__dut__DOT__core__DOT__state_update = 0;
    CData/*0:0*/ tb_sha256_public__DOT__dut__DOT__core__DOT__first_block;
    tb_sha256_public__DOT__dut__DOT__core__DOT__first_block = 0;
    IData/*31:0*/ tb_sha256_public__DOT__dut__DOT__core__DOT__t1;
    tb_sha256_public__DOT__dut__DOT__core__DOT__t1 = 0;
    IData/*31:0*/ tb_sha256_public__DOT__dut__DOT__core__DOT__t2;
    tb_sha256_public__DOT__dut__DOT__core__DOT__t2 = 0;
    CData/*0:0*/ tb_sha256_public__DOT__dut__DOT__core__DOT__w_init;
    tb_sha256_public__DOT__dut__DOT__core__DOT__w_init = 0;
    CData/*0:0*/ tb_sha256_public__DOT__dut__DOT__core__DOT__w_next;
    tb_sha256_public__DOT__dut__DOT__core__DOT__w_next = 0;
    IData/*31:0*/ tb_sha256_public__DOT__dut__DOT__core__DOT__t1_logic__DOT__sum1;
    tb_sha256_public__DOT__dut__DOT__core__DOT__t1_logic__DOT__sum1 = 0;
    IData/*31:0*/ tb_sha256_public__DOT__dut__DOT__core__DOT__t1_logic__DOT__ch;
    tb_sha256_public__DOT__dut__DOT__core__DOT__t1_logic__DOT__ch = 0;
    IData/*31:0*/ tb_sha256_public__DOT__dut__DOT__core__DOT__t2_logic__DOT__sum0;
    tb_sha256_public__DOT__dut__DOT__core__DOT__t2_logic__DOT__sum0 = 0;
    IData/*31:0*/ tb_sha256_public__DOT__dut__DOT__core__DOT__t2_logic__DOT__maj;
    tb_sha256_public__DOT__dut__DOT__core__DOT__t2_logic__DOT__maj = 0;
    IData/*31:0*/ tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_new;
    tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_new = 0;
    IData/*31:0*/ tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem_update_logic__DOT__w_0;
    tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem_update_logic__DOT__w_0 = 0;
    IData/*31:0*/ tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem_update_logic__DOT__w_1;
    tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem_update_logic__DOT__w_1 = 0;
    IData/*31:0*/ tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem_update_logic__DOT__w_9;
    tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem_update_logic__DOT__w_9 = 0;
    IData/*31:0*/ tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem_update_logic__DOT__w_14;
    tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem_update_logic__DOT__w_14 = 0;
    IData/*31:0*/ tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem_update_logic__DOT__d0;
    tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem_update_logic__DOT__d0 = 0;
    IData/*31:0*/ tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem_update_logic__DOT__d1;
    tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem_update_logic__DOT__d1 = 0;
    // Body
    vlSelfRef.tb_sha256_public__DOT__dut__DOT__block_we = 0U;
    vlSelfRef.tb_sha256_public__DOT__dut__DOT__mode_we = 0U;
    vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__digest_valid_we = 0U;
    vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__digest_valid_new = 0U;
    vlSelfRef.tb_sha256_public__DOT__dut__DOT__mode_new = 0U;
    vlSelfRef.tb_sha256_public__DOT__dut__DOT__next_new = 0U;
    vlSelfRef.tb_sha256_public__DOT__dut__DOT__init_new = 0U;
    vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__sha256_ctrl_new = 0U;
    vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__sha256_ctrl_we = 0U;
    vlSelfRef.tb_sha256_public__DOT__dut__DOT__tmp_read_data = 0U;
    if (vlSelfRef.tb_sha256_public__DOT__cs) {
        if (vlSelfRef.tb_sha256_public__DOT__we) {
            if (((0x10U <= (IData)(vlSelfRef.tb_sha256_public__DOT__address)) 
                 & (0x1fU >= (IData)(vlSelfRef.tb_sha256_public__DOT__address)))) {
                vlSelfRef.tb_sha256_public__DOT__dut__DOT__block_we = 1U;
            }
            if ((8U == (IData)(vlSelfRef.tb_sha256_public__DOT__address))) {
                vlSelfRef.tb_sha256_public__DOT__dut__DOT__mode_we = 1U;
                vlSelfRef.tb_sha256_public__DOT__dut__DOT__mode_new 
                    = (1U & (vlSelfRef.tb_sha256_public__DOT__write_data 
                             >> 2U));
                vlSelfRef.tb_sha256_public__DOT__dut__DOT__next_new 
                    = (1U & (vlSelfRef.tb_sha256_public__DOT__write_data 
                             >> 1U));
                vlSelfRef.tb_sha256_public__DOT__dut__DOT__init_new 
                    = (1U & vlSelfRef.tb_sha256_public__DOT__write_data);
            }
        }
        if ((1U & (~ (IData)(vlSelfRef.tb_sha256_public__DOT__we)))) {
            if (((0x10U <= (IData)(vlSelfRef.tb_sha256_public__DOT__address)) 
                 & (0x1fU >= (IData)(vlSelfRef.tb_sha256_public__DOT__address)))) {
                vlSelfRef.tb_sha256_public__DOT__dut__DOT__tmp_read_data 
                    = vlSelfRef.tb_sha256_public__DOT__dut__DOT__block_reg
                    [(0x0000000fU & (IData)(vlSelfRef.tb_sha256_public__DOT__address))];
            }
            if (((0x20U <= (IData)(vlSelfRef.tb_sha256_public__DOT__address)) 
                 & (0x27U >= (IData)(vlSelfRef.tb_sha256_public__DOT__address)))) {
                vlSelfRef.tb_sha256_public__DOT__dut__DOT__tmp_read_data 
                    = vlSelfRef.tb_sha256_public__DOT__dut__DOT__digest_reg
                    [(7U & ((IData)(7U) - ((IData)(vlSelfRef.tb_sha256_public__DOT__address) 
                                           - (IData)(0x00000020U))))];
            }
            if ((0U == (IData)(vlSelfRef.tb_sha256_public__DOT__address))) {
                vlSelfRef.tb_sha256_public__DOT__dut__DOT__tmp_read_data = 0x73686132U;
            } else if ((1U == (IData)(vlSelfRef.tb_sha256_public__DOT__address))) {
                vlSelfRef.tb_sha256_public__DOT__dut__DOT__tmp_read_data = 0x2d323536U;
            } else if ((2U == (IData)(vlSelfRef.tb_sha256_public__DOT__address))) {
                vlSelfRef.tb_sha256_public__DOT__dut__DOT__tmp_read_data = 0x312e3830U;
            } else if ((8U == (IData)(vlSelfRef.tb_sha256_public__DOT__address))) {
                vlSelfRef.tb_sha256_public__DOT__dut__DOT__tmp_read_data 
                    = (((IData)(vlSelfRef.tb_sha256_public__DOT__dut__DOT__mode_reg) 
                        << 2U) | (((IData)(vlSelfRef.tb_sha256_public__DOT__dut__DOT__next_reg) 
                                   << 1U) | (IData)(vlSelfRef.tb_sha256_public__DOT__dut__DOT__init_reg)));
            } else if ((9U == (IData)(vlSelfRef.tb_sha256_public__DOT__address))) {
                vlSelfRef.tb_sha256_public__DOT__dut__DOT__tmp_read_data 
                    = (((IData)(vlSelfRef.tb_sha256_public__DOT__dut__DOT__digest_valid_reg) 
                        << 1U) | (IData)(vlSelfRef.tb_sha256_public__DOT__dut__DOT__ready_reg));
            }
        }
    }
    tb_sha256_public__DOT__dut__DOT__core__DOT__t_ctr_inc = 0U;
    tb_sha256_public__DOT__dut__DOT__core__DOT__t_ctr_rst = 0U;
    tb_sha256_public__DOT__dut__DOT__core__DOT__t2_logic__DOT__sum0 
        = ((((vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__a_reg 
              << 0x0000001eU) | (vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__a_reg 
                                 >> 2U)) ^ ((vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__a_reg 
                                             << 0x00000013U) 
                                            | (vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__a_reg 
                                               >> 0x0dU))) 
           ^ ((vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__a_reg 
               << 0x0000000aU) | (vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__a_reg 
                                  >> 0x16U)));
    tb_sha256_public__DOT__dut__DOT__core__DOT__t2_logic__DOT__maj 
        = (((vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__a_reg 
             & vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__b_reg) 
            ^ (vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__a_reg 
               & vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__c_reg)) 
           ^ (vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__b_reg 
              & vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__c_reg));
    tb_sha256_public__DOT__dut__DOT__core__DOT__t2 
        = (tb_sha256_public__DOT__dut__DOT__core__DOT__t2_logic__DOT__sum0 
           + tb_sha256_public__DOT__dut__DOT__core__DOT__t2_logic__DOT__maj);
    tb_sha256_public__DOT__dut__DOT__core__DOT__digest_update = 0U;
    tb_sha256_public__DOT__dut__DOT__core__DOT__digest_init = 0U;
    tb_sha256_public__DOT__dut__DOT__core__DOT__first_block = 0U;
    tb_sha256_public__DOT__dut__DOT__core__DOT__state_update = 0U;
    tb_sha256_public__DOT__dut__DOT__core__DOT__state_init = 0U;
    tb_sha256_public__DOT__dut__DOT__core_block[0U] 
        = vlSelfRef.tb_sha256_public__DOT__dut__DOT__block_reg[15U];
    tb_sha256_public__DOT__dut__DOT__core_block[1U] 
        = (IData)((((QData)((IData)(vlSelfRef.tb_sha256_public__DOT__dut__DOT__block_reg[13U])) 
                    << 0x00000020U) | (QData)((IData)(vlSelfRef.tb_sha256_public__DOT__dut__DOT__block_reg[14U]))));
    tb_sha256_public__DOT__dut__DOT__core_block[2U] 
        = (IData)(((((QData)((IData)(vlSelfRef.tb_sha256_public__DOT__dut__DOT__block_reg[13U])) 
                     << 0x00000020U) | (QData)((IData)(vlSelfRef.tb_sha256_public__DOT__dut__DOT__block_reg[14U]))) 
                   >> 0x00000020U));
    tb_sha256_public__DOT__dut__DOT__core_block[3U] 
        = vlSelfRef.tb_sha256_public__DOT__dut__DOT__block_reg[12U];
    tb_sha256_public__DOT__dut__DOT__core_block[4U] 
        = (IData)((((QData)((IData)(vlSelfRef.tb_sha256_public__DOT__dut__DOT__block_reg[10U])) 
                    << 0x00000020U) | (QData)((IData)(vlSelfRef.tb_sha256_public__DOT__dut__DOT__block_reg[11U]))));
    tb_sha256_public__DOT__dut__DOT__core_block[5U] 
        = (IData)(((((QData)((IData)(vlSelfRef.tb_sha256_public__DOT__dut__DOT__block_reg[10U])) 
                     << 0x00000020U) | (QData)((IData)(vlSelfRef.tb_sha256_public__DOT__dut__DOT__block_reg[11U]))) 
                   >> 0x00000020U));
    tb_sha256_public__DOT__dut__DOT__core_block[6U] 
        = vlSelfRef.tb_sha256_public__DOT__dut__DOT__block_reg[9U];
    tb_sha256_public__DOT__dut__DOT__core_block[7U] 
        = (IData)((((QData)((IData)(vlSelfRef.tb_sha256_public__DOT__dut__DOT__block_reg[7U])) 
                    << 0x00000020U) | (QData)((IData)(vlSelfRef.tb_sha256_public__DOT__dut__DOT__block_reg[8U]))));
    tb_sha256_public__DOT__dut__DOT__core_block[8U] 
        = (IData)(((((QData)((IData)(vlSelfRef.tb_sha256_public__DOT__dut__DOT__block_reg[7U])) 
                     << 0x00000020U) | (QData)((IData)(vlSelfRef.tb_sha256_public__DOT__dut__DOT__block_reg[8U]))) 
                   >> 0x00000020U));
    tb_sha256_public__DOT__dut__DOT__core_block[9U] 
        = vlSelfRef.tb_sha256_public__DOT__dut__DOT__block_reg[6U];
    tb_sha256_public__DOT__dut__DOT__core_block[10U] 
        = (IData)((((QData)((IData)(vlSelfRef.tb_sha256_public__DOT__dut__DOT__block_reg[4U])) 
                    << 0x00000020U) | (QData)((IData)(vlSelfRef.tb_sha256_public__DOT__dut__DOT__block_reg[5U]))));
    tb_sha256_public__DOT__dut__DOT__core_block[11U] 
        = (IData)(((((QData)((IData)(vlSelfRef.tb_sha256_public__DOT__dut__DOT__block_reg[4U])) 
                     << 0x00000020U) | (QData)((IData)(vlSelfRef.tb_sha256_public__DOT__dut__DOT__block_reg[5U]))) 
                   >> 0x00000020U));
    tb_sha256_public__DOT__dut__DOT__core_block[12U] 
        = vlSelfRef.tb_sha256_public__DOT__dut__DOT__block_reg[3U];
    tb_sha256_public__DOT__dut__DOT__core_block[13U] 
        = (IData)((((QData)((IData)(vlSelfRef.tb_sha256_public__DOT__dut__DOT__block_reg[1U])) 
                    << 0x00000020U) | (QData)((IData)(vlSelfRef.tb_sha256_public__DOT__dut__DOT__block_reg[2U]))));
    tb_sha256_public__DOT__dut__DOT__core_block[14U] 
        = (IData)(((((QData)((IData)(vlSelfRef.tb_sha256_public__DOT__dut__DOT__block_reg[1U])) 
                     << 0x00000020U) | (QData)((IData)(vlSelfRef.tb_sha256_public__DOT__dut__DOT__block_reg[2U]))) 
                   >> 0x00000020U));
    tb_sha256_public__DOT__dut__DOT__core_block[15U] 
        = vlSelfRef.tb_sha256_public__DOT__dut__DOT__block_reg[0U];
    tb_sha256_public__DOT__dut__DOT__core__DOT__w_next = 0U;
    if ((0U != (IData)(vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__sha256_ctrl_reg))) {
        if ((1U == (IData)(vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__sha256_ctrl_reg))) {
            tb_sha256_public__DOT__dut__DOT__core__DOT__t_ctr_inc = 1U;
            tb_sha256_public__DOT__dut__DOT__core__DOT__state_update = 1U;
            tb_sha256_public__DOT__dut__DOT__core__DOT__w_next = 1U;
        }
        if ((1U != (IData)(vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__sha256_ctrl_reg))) {
            if ((2U == (IData)(vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__sha256_ctrl_reg))) {
                tb_sha256_public__DOT__dut__DOT__core__DOT__digest_update = 1U;
            }
        }
    }
    tb_sha256_public__DOT__dut__DOT__core__DOT__w_init = 0U;
    if ((0U == (IData)(vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__sha256_ctrl_reg))) {
        if (vlSelfRef.tb_sha256_public__DOT__dut__DOT__init_reg) {
            vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__digest_valid_we = 1U;
            vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__digest_valid_new = 0U;
            vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__sha256_ctrl_new = 1U;
            vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__sha256_ctrl_we = 1U;
            tb_sha256_public__DOT__dut__DOT__core__DOT__t_ctr_rst = 1U;
            tb_sha256_public__DOT__dut__DOT__core__DOT__digest_init = 1U;
            tb_sha256_public__DOT__dut__DOT__core__DOT__first_block = 1U;
            tb_sha256_public__DOT__dut__DOT__core__DOT__state_init = 1U;
            tb_sha256_public__DOT__dut__DOT__core__DOT__w_init = 1U;
        }
        if (vlSelfRef.tb_sha256_public__DOT__dut__DOT__next_reg) {
            vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__digest_valid_we = 1U;
            vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__digest_valid_new = 0U;
            vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__sha256_ctrl_new = 1U;
            vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__sha256_ctrl_we = 1U;
            tb_sha256_public__DOT__dut__DOT__core__DOT__t_ctr_rst = 1U;
            tb_sha256_public__DOT__dut__DOT__core__DOT__state_init = 1U;
            tb_sha256_public__DOT__dut__DOT__core__DOT__w_init = 1U;
        }
    } else {
        if ((1U != (IData)(vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__sha256_ctrl_reg))) {
            if ((2U == (IData)(vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__sha256_ctrl_reg))) {
                vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__digest_valid_we = 1U;
                vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__digest_valid_new = 1U;
            }
        }
        if ((1U == (IData)(vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__sha256_ctrl_reg))) {
            if ((0x3fU == (IData)(vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__t_ctr_reg))) {
                vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__sha256_ctrl_new = 2U;
                vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__sha256_ctrl_we = 1U;
            }
        } else if ((2U == (IData)(vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__sha256_ctrl_reg))) {
            vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__sha256_ctrl_new = 0U;
            vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__sha256_ctrl_we = 1U;
        }
    }
    vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__t_ctr_we = 0U;
    if (tb_sha256_public__DOT__dut__DOT__core__DOT__t_ctr_rst) {
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__t_ctr_we = 1U;
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__t_ctr_new = 0U;
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__t_ctr_new = 0U;
    } else {
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__t_ctr_new = 0U;
    }
    if (tb_sha256_public__DOT__dut__DOT__core__DOT__t_ctr_inc) {
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__t_ctr_we = 1U;
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__t_ctr_new 
            = (0x0000003fU & ((IData)(1U) + (IData)(vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__t_ctr_reg)));
    }
    vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H_we = 0U;
    vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H0_new = 0U;
    vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H1_new = 0U;
    vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H2_new = 0U;
    vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H3_new = 0U;
    vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H4_new = 0U;
    vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H5_new = 0U;
    vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H6_new = 0U;
    if (tb_sha256_public__DOT__dut__DOT__core__DOT__digest_init) {
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H_we = 1U;
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H7_new = 0U;
        if (vlSelfRef.tb_sha256_public__DOT__dut__DOT__mode_reg) {
            vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H0_new = 0x6a09e667U;
            vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H1_new = 0xbb67ae85U;
            vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H2_new = 0x3c6ef372U;
            vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H3_new = 0xa54ff53aU;
            vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H4_new = 0x510e527fU;
            vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H5_new = 0x9b05688cU;
            vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H6_new = 0x1f83d9abU;
            vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H7_new = 0x5be0cd19U;
        } else {
            vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H0_new = 0xc1059ed8U;
            vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H1_new = 0x367cd507U;
            vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H2_new = 0x3070dd17U;
            vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H3_new = 0xf70e5939U;
            vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H4_new = 0xffc00b31U;
            vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H5_new = 0x68581511U;
            vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H6_new = 0x64f98fa7U;
            vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H7_new = 0xbefa4fa4U;
        }
    } else {
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H7_new = 0U;
    }
    if (tb_sha256_public__DOT__dut__DOT__core__DOT__digest_update) {
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H_we = 1U;
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H0_new 
            = (vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H0_reg 
               + vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__a_reg);
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H1_new 
            = (vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H1_reg 
               + vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__b_reg);
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H2_new 
            = (vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H2_reg 
               + vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__c_reg);
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H3_new 
            = (vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H3_reg 
               + vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__d_reg);
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H4_new 
            = (vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H4_reg 
               + vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__e_reg);
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H5_new 
            = (vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H5_reg 
               + vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__f_reg);
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H6_new 
            = (vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H6_reg 
               + vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__g_reg);
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H7_new 
            = (vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H7_reg 
               + vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__h_reg);
    }
    vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__a_h_we = 0U;
    vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__b_new = 0U;
    vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__c_new = 0U;
    vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__d_new = 0U;
    vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__f_new = 0U;
    vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__g_new = 0U;
    vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__h_new = 0U;
    vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_ctr_we = 0U;
    vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem_we = 0U;
    vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_ctr_new = 0U;
    if (tb_sha256_public__DOT__dut__DOT__core__DOT__w_init) {
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_ctr_we = 1U;
    }
    if (tb_sha256_public__DOT__dut__DOT__core__DOT__w_next) {
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_ctr_we = 1U;
    }
    if (tb_sha256_public__DOT__dut__DOT__core__DOT__w_init) {
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem_we = 1U;
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_ctr_new = 0U;
    }
    if (tb_sha256_public__DOT__dut__DOT__core__DOT__w_next) {
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_ctr_new 
            = (0x0000003fU & ((IData)(1U) + (IData)(vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_ctr_reg)));
    }
    vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem12_new = 0U;
    vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem11_new = 0U;
    vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem10_new = 0U;
    vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem09_new = 0U;
    vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem08_new = 0U;
    vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem07_new = 0U;
    vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem06_new = 0U;
    vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem05_new = 0U;
    vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem04_new = 0U;
    vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem03_new = 0U;
    vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem02_new = 0U;
    vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem01_new = 0U;
    vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem00_new = 0U;
    vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem13_new = 0U;
    vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem14_new = 0U;
    if (tb_sha256_public__DOT__dut__DOT__core__DOT__w_init) {
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem12_new 
            = tb_sha256_public__DOT__dut__DOT__core_block[3U];
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem11_new 
            = tb_sha256_public__DOT__dut__DOT__core_block[4U];
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem10_new 
            = tb_sha256_public__DOT__dut__DOT__core_block[5U];
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem09_new 
            = tb_sha256_public__DOT__dut__DOT__core_block[6U];
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem08_new 
            = tb_sha256_public__DOT__dut__DOT__core_block[7U];
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem07_new 
            = tb_sha256_public__DOT__dut__DOT__core_block[8U];
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem06_new 
            = tb_sha256_public__DOT__dut__DOT__core_block[9U];
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem05_new 
            = tb_sha256_public__DOT__dut__DOT__core_block[10U];
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem04_new 
            = tb_sha256_public__DOT__dut__DOT__core_block[11U];
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem03_new 
            = tb_sha256_public__DOT__dut__DOT__core_block[12U];
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem02_new 
            = tb_sha256_public__DOT__dut__DOT__core_block[13U];
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem01_new 
            = tb_sha256_public__DOT__dut__DOT__core_block[14U];
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem00_new 
            = tb_sha256_public__DOT__dut__DOT__core_block[15U];
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem13_new 
            = tb_sha256_public__DOT__dut__DOT__core_block[2U];
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem14_new 
            = tb_sha256_public__DOT__dut__DOT__core_block[1U];
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem15_new = 0U;
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem15_new 
            = tb_sha256_public__DOT__dut__DOT__core_block[0U];
    } else {
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem15_new = 0U;
    }
    tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem_update_logic__DOT__w_0 
        = vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem[0U];
    tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem_update_logic__DOT__w_1 
        = vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem[1U];
    tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem_update_logic__DOT__w_9 
        = vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem[9U];
    tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem_update_logic__DOT__w_14 
        = vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem[14U];
    tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem_update_logic__DOT__d0 
        = ((((tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem_update_logic__DOT__w_1 
              << 0x00000019U) | (tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem_update_logic__DOT__w_1 
                                 >> 7U)) ^ ((tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem_update_logic__DOT__w_1 
                                             << 0x0000000eU) 
                                            | (tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem_update_logic__DOT__w_1 
                                               >> 0x12U))) 
           ^ (tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem_update_logic__DOT__w_1 
              >> 3U));
    tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem_update_logic__DOT__d1 
        = ((((tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem_update_logic__DOT__w_14 
              << 0x0000000fU) | (tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem_update_logic__DOT__w_14 
                                 >> 0x11U)) ^ ((tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem_update_logic__DOT__w_14 
                                                << 0x0000000dU) 
                                               | (tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem_update_logic__DOT__w_14 
                                                  >> 0x13U))) 
           ^ (tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem_update_logic__DOT__w_14 
              >> 0x0aU));
    tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_new 
        = (((tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem_update_logic__DOT__d1 
             + tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem_update_logic__DOT__w_9) 
            + tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem_update_logic__DOT__d0) 
           + tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem_update_logic__DOT__w_0);
    if (((IData)(tb_sha256_public__DOT__dut__DOT__core__DOT__w_next) 
         & (0x0fU < (IData)(vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_ctr_reg)))) {
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem_we = 1U;
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem12_new 
            = vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem[13U];
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem11_new 
            = vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem[12U];
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem10_new 
            = vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem[11U];
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem09_new 
            = vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem[10U];
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem08_new 
            = vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem[9U];
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem07_new 
            = vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem[8U];
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem06_new 
            = vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem[7U];
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem05_new 
            = vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem[6U];
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem04_new 
            = vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem[5U];
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem03_new 
            = vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem[4U];
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem02_new 
            = vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem[3U];
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem01_new 
            = vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem[2U];
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem00_new 
            = vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem[1U];
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem13_new 
            = vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem[14U];
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem14_new 
            = vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem[15U];
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem15_new 
            = tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_new;
    }
    tb_sha256_public__DOT__dut__DOT__core__DOT__t1_logic__DOT__sum1 
        = ((((vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__e_reg 
              << 0x0000001aU) | (vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__e_reg 
                                 >> 6U)) ^ ((vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__e_reg 
                                             << 0x00000015U) 
                                            | (vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__e_reg 
                                               >> 0x0bU))) 
           ^ ((vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__e_reg 
               << 7U) | (vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__e_reg 
                         >> 0x19U)));
    tb_sha256_public__DOT__dut__DOT__core__DOT__t1_logic__DOT__ch 
        = ((vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__e_reg 
            & vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__f_reg) 
           ^ ((~ vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__e_reg) 
              & vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__g_reg));
    tb_sha256_public__DOT__dut__DOT__core__DOT__t1 
        = ((((vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__h_reg 
              + tb_sha256_public__DOT__dut__DOT__core__DOT__t1_logic__DOT__sum1) 
             + tb_sha256_public__DOT__dut__DOT__core__DOT__t1_logic__DOT__ch) 
            + ((0x10U > (IData)(vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_ctr_reg))
                ? vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem
               [(0x0000000fU & (IData)(vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_ctr_reg))]
                : tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_new)) 
           + Vtb_sha256_public__ConstPool__TABLE_he7ba5b37_0
           [vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__t_ctr_reg]);
    vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__a_new = 0U;
    if (tb_sha256_public__DOT__dut__DOT__core__DOT__state_init) {
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__a_h_we = 1U;
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__e_new = 0U;
        if (tb_sha256_public__DOT__dut__DOT__core__DOT__first_block) {
            if (vlSelfRef.tb_sha256_public__DOT__dut__DOT__mode_reg) {
                vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__b_new = 0xbb67ae85U;
                vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__c_new = 0x3c6ef372U;
                vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__d_new = 0xa54ff53aU;
                vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__f_new = 0x9b05688cU;
                vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__g_new = 0x1f83d9abU;
                vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__h_new = 0x5be0cd19U;
                vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__a_new = 0x6a09e667U;
                vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__e_new = 0x510e527fU;
            } else {
                vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__b_new = 0x367cd507U;
                vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__c_new = 0x3070dd17U;
                vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__d_new = 0xf70e5939U;
                vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__f_new = 0x68581511U;
                vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__g_new = 0x64f98fa7U;
                vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__h_new = 0xbefa4fa4U;
                vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__a_new = 0xc1059ed8U;
                vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__e_new = 0xffc00b31U;
            }
        } else {
            vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__b_new 
                = vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H1_reg;
            vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__c_new 
                = vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H2_reg;
            vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__d_new 
                = vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H3_reg;
            vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__f_new 
                = vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H5_reg;
            vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__g_new 
                = vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H6_reg;
            vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__h_new 
                = vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H7_reg;
            vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__a_new 
                = vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H0_reg;
            vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__e_new 
                = vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H4_reg;
        }
    } else {
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__e_new = 0U;
    }
    if (tb_sha256_public__DOT__dut__DOT__core__DOT__state_update) {
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__a_h_we = 1U;
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__b_new 
            = vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__a_reg;
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__c_new 
            = vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__b_reg;
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__d_new 
            = vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__c_reg;
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__f_new 
            = vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__e_reg;
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__g_new 
            = vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__f_reg;
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__h_new 
            = vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__g_reg;
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__a_new 
            = (tb_sha256_public__DOT__dut__DOT__core__DOT__t1 
               + tb_sha256_public__DOT__dut__DOT__core__DOT__t2);
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__e_new 
            = (vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__d_reg 
               + tb_sha256_public__DOT__dut__DOT__core__DOT__t1);
    }
}

VL_ATTR_COLD bool Vtb_sha256_public___024root___eval_phase__stl(Vtb_sha256_public___024root* vlSelf) {
    VL_DEBUG_IF(VL_DBG_MSGF("+    Vtb_sha256_public___024root___eval_phase__stl\n"); );
    Vtb_sha256_public__Syms* const __restrict vlSymsp VL_ATTR_UNUSED = vlSelf->vlSymsp;
    auto& vlSelfRef = std::ref(*vlSelf).get();
    // Locals
    CData/*0:0*/ __VstlExecute;
    // Body
    {
        // Inlined CFunc: _eval_triggers_vec__stl
        vlSelfRef.__VstlTriggered[0U] = ((0xfffffffffffffffeULL 
                                          & vlSelfRef.__VstlTriggered[0U]) 
                                         | (IData)((IData)(vlSelfRef.__VstlFirstIteration)));
    }
#ifdef VL_DEBUG
    if (VL_UNLIKELY(vlSymsp->_vm_contextp__->debug())) {
        Vtb_sha256_public___024root___dump_triggers__stl(vlSelfRef.__VstlTriggered, "stl"s);
    }
#endif
    __VstlExecute = Vtb_sha256_public___024root___trigger_anySet__stl(vlSelfRef.__VstlTriggered);
    if (__VstlExecute) {
        {
            // Inlined CFunc: _eval_stl
            if ((1ULL & vlSelfRef.__VstlTriggered[0U])) {
                Vtb_sha256_public___024root___stl_sequent__TOP__0(vlSelf);
            }
        }
    }
    return (__VstlExecute);
}

bool Vtb_sha256_public___024root___trigger_anySet__act(const VlUnpacked<QData/*63:0*/, 1> &in);

#ifdef VL_DEBUG
VL_ATTR_COLD void Vtb_sha256_public___024root___dump_triggers__act(const VlUnpacked<QData/*63:0*/, 1> &triggers, const std::string &tag) {
    VL_DEBUG_IF(VL_DBG_MSGF("+    Vtb_sha256_public___024root___dump_triggers__act\n"); );
    // Body
    if ((1U & (~ (IData)(Vtb_sha256_public___024root___trigger_anySet__act(triggers))))) {
        VL_DBG_MSGS("         No '" + tag + "' region triggers active\n");
    }
    if ((1U & (IData)(triggers[0U]))) {
        VL_DBG_MSGS("         '" + tag + "' region trigger index 0 is active: @(posedge tb_sha256_public.clk)\n");
    }
    if ((1U & (IData)((triggers[0U] >> 1U)))) {
        VL_DBG_MSGS("         '" + tag + "' region trigger index 1 is active: @(negedge tb_sha256_public.reset_n)\n");
    }
    if ((1U & (IData)((triggers[0U] >> 2U)))) {
        VL_DBG_MSGS("         '" + tag + "' region trigger index 2 is active: @([true] __VdlySched.awaitingCurrentTime())\n");
    }
    if ((1U & (IData)((triggers[0U] >> 3U)))) {
        VL_DBG_MSGS("         '" + tag + "' region trigger index 3 is active: @(negedge tb_sha256_public.clk)\n");
    }
}
#endif  // VL_DEBUG

VL_ATTR_COLD void Vtb_sha256_public___024root___ctor_var_reset(Vtb_sha256_public___024root* vlSelf) {
    VL_DEBUG_IF(VL_DBG_MSGF("+    Vtb_sha256_public___024root___ctor_var_reset\n"); );
    Vtb_sha256_public__Syms* const __restrict vlSymsp VL_ATTR_UNUSED = vlSelf->vlSymsp;
    auto& vlSelfRef = std::ref(*vlSelf).get();
    // Body
    const uint64_t __VscopeHash = VL_MURMUR64_HASH(vlSelf->vlNamep);
    vlSelf->tb_sha256_public__DOT__file_index = VL_SCOPED_RAND_RESET_I(32, __VscopeHash, 12888887509502229902ull);
    vlSelf->tb_sha256_public__DOT__mode = VL_SCOPED_RAND_RESET_I(32, __VscopeHash, 16974003184463877795ull);
    vlSelf->tb_sha256_public__DOT__reset_kind = VL_SCOPED_RAND_RESET_I(32, __VscopeHash, 6575811339195490337ull);
    vlSelf->tb_sha256_public__DOT__block_count = VL_SCOPED_RAND_RESET_I(32, __VscopeHash, 11608086055071584609ull);
    vlSelf->tb_sha256_public__DOT__j = VL_SCOPED_RAND_RESET_I(32, __VscopeHash, 4150167549721741054ull);
    vlSelf->tb_sha256_public__DOT__k = VL_SCOPED_RAND_RESET_I(32, __VscopeHash, 17562889702495432738ull);
    vlSelf->tb_sha256_public__DOT__end_count = VL_SCOPED_RAND_RESET_I(32, __VscopeHash, 6626433442575278040ull);
    for (int __Vi0 = 0; __Vi0 < 17; ++__Vi0) {
        VL_SCOPED_RAND_RESET_W(512, vlSelf->tb_sha256_public__DOT__blocks[__Vi0], __VscopeHash, 18008168074374157120ull);
    }
    for (int __Vi0 = 0; __Vi0 < 17; ++__Vi0) {
        vlSelf->tb_sha256_public__DOT__gaps[__Vi0] = VL_SCOPED_RAND_RESET_I(32, __VscopeHash, 14742463962401623340ull);
    }
    VL_SCOPED_RAND_RESET_W(256, vlSelf->tb_sha256_public__DOT__expected_digest, __VscopeHash, 594084418373588884ull);
    VL_SCOPED_RAND_RESET_W(256, vlSelf->tb_sha256_public__DOT__observed_digest, __VscopeHash, 8658098149026911604ull);
    vlSelf->tb_sha256_public__DOT__value = VL_SCOPED_RAND_RESET_I(32, __VscopeHash, 9014953275127524457ull);
    vlSelf->tb_sha256_public__DOT__dut__DOT__init_reg = VL_SCOPED_RAND_RESET_I(1, __VscopeHash, 11177938812860245900ull);
    vlSelf->tb_sha256_public__DOT__dut__DOT__init_new = VL_SCOPED_RAND_RESET_I(1, __VscopeHash, 10011082711021485850ull);
    vlSelf->tb_sha256_public__DOT__dut__DOT__next_reg = VL_SCOPED_RAND_RESET_I(1, __VscopeHash, 12045522978626311405ull);
    vlSelf->tb_sha256_public__DOT__dut__DOT__next_new = VL_SCOPED_RAND_RESET_I(1, __VscopeHash, 13236084024586792311ull);
    vlSelf->tb_sha256_public__DOT__dut__DOT__mode_reg = VL_SCOPED_RAND_RESET_I(1, __VscopeHash, 6637463185622035844ull);
    vlSelf->tb_sha256_public__DOT__dut__DOT__mode_new = VL_SCOPED_RAND_RESET_I(1, __VscopeHash, 5375965814901174766ull);
    vlSelf->tb_sha256_public__DOT__dut__DOT__mode_we = VL_SCOPED_RAND_RESET_I(1, __VscopeHash, 12471447900055531262ull);
    vlSelf->tb_sha256_public__DOT__dut__DOT__ready_reg = VL_SCOPED_RAND_RESET_I(1, __VscopeHash, 15776813990520363600ull);
    for (int __Vi0 = 0; __Vi0 < 16; ++__Vi0) {
        vlSelf->tb_sha256_public__DOT__dut__DOT__block_reg[__Vi0] = VL_SCOPED_RAND_RESET_I(32, __VscopeHash, 14987803445534101386ull);
    }
    vlSelf->tb_sha256_public__DOT__dut__DOT__block_we = VL_SCOPED_RAND_RESET_I(1, __VscopeHash, 6465089272348561695ull);
    VL_SCOPED_RAND_RESET_W(256, vlSelf->tb_sha256_public__DOT__dut__DOT__digest_reg, __VscopeHash, 4714478693590288248ull);
    vlSelf->tb_sha256_public__DOT__dut__DOT__digest_valid_reg = VL_SCOPED_RAND_RESET_I(1, __VscopeHash, 14330874971255800841ull);
    vlSelf->tb_sha256_public__DOT__dut__DOT__tmp_read_data = VL_SCOPED_RAND_RESET_I(32, __VscopeHash, 1578563062649027279ull);
    vlSelf->tb_sha256_public__DOT__dut__DOT__core__DOT__a_reg = VL_SCOPED_RAND_RESET_I(32, __VscopeHash, 1491134657817924948ull);
    vlSelf->tb_sha256_public__DOT__dut__DOT__core__DOT__a_new = VL_SCOPED_RAND_RESET_I(32, __VscopeHash, 12519068711085348130ull);
    vlSelf->tb_sha256_public__DOT__dut__DOT__core__DOT__b_reg = VL_SCOPED_RAND_RESET_I(32, __VscopeHash, 2279383397502158867ull);
    vlSelf->tb_sha256_public__DOT__dut__DOT__core__DOT__b_new = VL_SCOPED_RAND_RESET_I(32, __VscopeHash, 6848698974530241121ull);
    vlSelf->tb_sha256_public__DOT__dut__DOT__core__DOT__c_reg = VL_SCOPED_RAND_RESET_I(32, __VscopeHash, 15786449101821123572ull);
    vlSelf->tb_sha256_public__DOT__dut__DOT__core__DOT__c_new = VL_SCOPED_RAND_RESET_I(32, __VscopeHash, 17476581907185674942ull);
    vlSelf->tb_sha256_public__DOT__dut__DOT__core__DOT__d_reg = VL_SCOPED_RAND_RESET_I(32, __VscopeHash, 17323648882986533082ull);
    vlSelf->tb_sha256_public__DOT__dut__DOT__core__DOT__d_new = VL_SCOPED_RAND_RESET_I(32, __VscopeHash, 13201911742174718693ull);
    vlSelf->tb_sha256_public__DOT__dut__DOT__core__DOT__e_reg = VL_SCOPED_RAND_RESET_I(32, __VscopeHash, 16691718834413502623ull);
    vlSelf->tb_sha256_public__DOT__dut__DOT__core__DOT__e_new = VL_SCOPED_RAND_RESET_I(32, __VscopeHash, 10945423131467484382ull);
    vlSelf->tb_sha256_public__DOT__dut__DOT__core__DOT__f_reg = VL_SCOPED_RAND_RESET_I(32, __VscopeHash, 7218461270573009128ull);
    vlSelf->tb_sha256_public__DOT__dut__DOT__core__DOT__f_new = VL_SCOPED_RAND_RESET_I(32, __VscopeHash, 15677635060451910450ull);
    vlSelf->tb_sha256_public__DOT__dut__DOT__core__DOT__g_reg = VL_SCOPED_RAND_RESET_I(32, __VscopeHash, 465193221671652757ull);
    vlSelf->tb_sha256_public__DOT__dut__DOT__core__DOT__g_new = VL_SCOPED_RAND_RESET_I(32, __VscopeHash, 10737956691061451946ull);
    vlSelf->tb_sha256_public__DOT__dut__DOT__core__DOT__h_reg = VL_SCOPED_RAND_RESET_I(32, __VscopeHash, 11231030412212549665ull);
    vlSelf->tb_sha256_public__DOT__dut__DOT__core__DOT__h_new = VL_SCOPED_RAND_RESET_I(32, __VscopeHash, 16691185067252355129ull);
    vlSelf->tb_sha256_public__DOT__dut__DOT__core__DOT__a_h_we = VL_SCOPED_RAND_RESET_I(1, __VscopeHash, 15775879833610312858ull);
    vlSelf->tb_sha256_public__DOT__dut__DOT__core__DOT__H0_reg = VL_SCOPED_RAND_RESET_I(32, __VscopeHash, 13080596889221501505ull);
    vlSelf->tb_sha256_public__DOT__dut__DOT__core__DOT__H0_new = VL_SCOPED_RAND_RESET_I(32, __VscopeHash, 15027719934143477965ull);
    vlSelf->tb_sha256_public__DOT__dut__DOT__core__DOT__H1_reg = VL_SCOPED_RAND_RESET_I(32, __VscopeHash, 7693309123017110968ull);
    vlSelf->tb_sha256_public__DOT__dut__DOT__core__DOT__H1_new = VL_SCOPED_RAND_RESET_I(32, __VscopeHash, 3927272505275127395ull);
    vlSelf->tb_sha256_public__DOT__dut__DOT__core__DOT__H2_reg = VL_SCOPED_RAND_RESET_I(32, __VscopeHash, 8183871901872574318ull);
    vlSelf->tb_sha256_public__DOT__dut__DOT__core__DOT__H2_new = VL_SCOPED_RAND_RESET_I(32, __VscopeHash, 11230275701722999129ull);
    vlSelf->tb_sha256_public__DOT__dut__DOT__core__DOT__H3_reg = VL_SCOPED_RAND_RESET_I(32, __VscopeHash, 12113597786375779890ull);
    vlSelf->tb_sha256_public__DOT__dut__DOT__core__DOT__H3_new = VL_SCOPED_RAND_RESET_I(32, __VscopeHash, 3801314789434727160ull);
    vlSelf->tb_sha256_public__DOT__dut__DOT__core__DOT__H4_reg = VL_SCOPED_RAND_RESET_I(32, __VscopeHash, 6273802889125422827ull);
    vlSelf->tb_sha256_public__DOT__dut__DOT__core__DOT__H4_new = VL_SCOPED_RAND_RESET_I(32, __VscopeHash, 14936711978481189584ull);
    vlSelf->tb_sha256_public__DOT__dut__DOT__core__DOT__H5_reg = VL_SCOPED_RAND_RESET_I(32, __VscopeHash, 15579854245288275084ull);
    vlSelf->tb_sha256_public__DOT__dut__DOT__core__DOT__H5_new = VL_SCOPED_RAND_RESET_I(32, __VscopeHash, 7406573056474286772ull);
    vlSelf->tb_sha256_public__DOT__dut__DOT__core__DOT__H6_reg = VL_SCOPED_RAND_RESET_I(32, __VscopeHash, 15213347117470052243ull);
    vlSelf->tb_sha256_public__DOT__dut__DOT__core__DOT__H6_new = VL_SCOPED_RAND_RESET_I(32, __VscopeHash, 16583068908996635681ull);
    vlSelf->tb_sha256_public__DOT__dut__DOT__core__DOT__H7_reg = VL_SCOPED_RAND_RESET_I(32, __VscopeHash, 7078878978008262464ull);
    vlSelf->tb_sha256_public__DOT__dut__DOT__core__DOT__H7_new = VL_SCOPED_RAND_RESET_I(32, __VscopeHash, 5231786379438323481ull);
    vlSelf->tb_sha256_public__DOT__dut__DOT__core__DOT__H_we = VL_SCOPED_RAND_RESET_I(1, __VscopeHash, 16312737461804660708ull);
    vlSelf->tb_sha256_public__DOT__dut__DOT__core__DOT__t_ctr_reg = VL_SCOPED_RAND_RESET_I(6, __VscopeHash, 18227644997289292045ull);
    vlSelf->tb_sha256_public__DOT__dut__DOT__core__DOT__t_ctr_new = VL_SCOPED_RAND_RESET_I(6, __VscopeHash, 16454114703093961205ull);
    vlSelf->tb_sha256_public__DOT__dut__DOT__core__DOT__t_ctr_we = VL_SCOPED_RAND_RESET_I(1, __VscopeHash, 13200775640795257618ull);
    vlSelf->tb_sha256_public__DOT__dut__DOT__core__DOT__digest_valid_reg = VL_SCOPED_RAND_RESET_I(1, __VscopeHash, 17160939859657211373ull);
    vlSelf->tb_sha256_public__DOT__dut__DOT__core__DOT__digest_valid_new = VL_SCOPED_RAND_RESET_I(1, __VscopeHash, 17125135225405333262ull);
    vlSelf->tb_sha256_public__DOT__dut__DOT__core__DOT__digest_valid_we = VL_SCOPED_RAND_RESET_I(1, __VscopeHash, 9759393564679816545ull);
    vlSelf->tb_sha256_public__DOT__dut__DOT__core__DOT__sha256_ctrl_reg = VL_SCOPED_RAND_RESET_I(2, __VscopeHash, 14633471090928062388ull);
    vlSelf->tb_sha256_public__DOT__dut__DOT__core__DOT__sha256_ctrl_new = VL_SCOPED_RAND_RESET_I(2, __VscopeHash, 2987499902752743110ull);
    vlSelf->tb_sha256_public__DOT__dut__DOT__core__DOT__sha256_ctrl_we = VL_SCOPED_RAND_RESET_I(1, __VscopeHash, 17873701112534208379ull);
    for (int __Vi0 = 0; __Vi0 < 16; ++__Vi0) {
        vlSelf->tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem[__Vi0] = VL_SCOPED_RAND_RESET_I(32, __VscopeHash, 16186458851180096836ull);
    }
    vlSelf->tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem00_new = VL_SCOPED_RAND_RESET_I(32, __VscopeHash, 14016531094530771500ull);
    vlSelf->tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem01_new = VL_SCOPED_RAND_RESET_I(32, __VscopeHash, 5837344337695534625ull);
    vlSelf->tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem02_new = VL_SCOPED_RAND_RESET_I(32, __VscopeHash, 1019484189738675571ull);
    vlSelf->tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem03_new = VL_SCOPED_RAND_RESET_I(32, __VscopeHash, 9465413838623972847ull);
    vlSelf->tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem04_new = VL_SCOPED_RAND_RESET_I(32, __VscopeHash, 8164709549663417150ull);
    vlSelf->tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem05_new = VL_SCOPED_RAND_RESET_I(32, __VscopeHash, 12447294090349600707ull);
    vlSelf->tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem06_new = VL_SCOPED_RAND_RESET_I(32, __VscopeHash, 5628126767731710697ull);
    vlSelf->tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem07_new = VL_SCOPED_RAND_RESET_I(32, __VscopeHash, 7103137217169722830ull);
    vlSelf->tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem08_new = VL_SCOPED_RAND_RESET_I(32, __VscopeHash, 37457060294865809ull);
    vlSelf->tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem09_new = VL_SCOPED_RAND_RESET_I(32, __VscopeHash, 10942109849101170832ull);
    vlSelf->tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem10_new = VL_SCOPED_RAND_RESET_I(32, __VscopeHash, 17660387179524687110ull);
    vlSelf->tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem11_new = VL_SCOPED_RAND_RESET_I(32, __VscopeHash, 13751588991972676002ull);
    vlSelf->tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem12_new = VL_SCOPED_RAND_RESET_I(32, __VscopeHash, 11337768698380422768ull);
    vlSelf->tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem13_new = VL_SCOPED_RAND_RESET_I(32, __VscopeHash, 258579655557577590ull);
    vlSelf->tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem14_new = VL_SCOPED_RAND_RESET_I(32, __VscopeHash, 4887193147849687528ull);
    vlSelf->tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem15_new = VL_SCOPED_RAND_RESET_I(32, __VscopeHash, 1914728032497565049ull);
    vlSelf->tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem_we = VL_SCOPED_RAND_RESET_I(1, __VscopeHash, 3775362764343144748ull);
    vlSelf->tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_ctr_reg = VL_SCOPED_RAND_RESET_I(6, __VscopeHash, 11474287491102301496ull);
    vlSelf->tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_ctr_new = VL_SCOPED_RAND_RESET_I(6, __VscopeHash, 11288513558106091429ull);
    vlSelf->tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_ctr_we = VL_SCOPED_RAND_RESET_I(1, __VscopeHash, 2225304055220687781ull);
    for (int __Vi0 = 0; __Vi0 < 1; ++__Vi0) {
        vlSelf->__VstlTriggered[__Vi0] = 0;
    }
    for (int __Vi0 = 0; __Vi0 < 1; ++__Vi0) {
        vlSelf->__VactTriggered[__Vi0] = 0;
    }
    for (int __Vi0 = 0; __Vi0 < 1; ++__Vi0) {
        vlSelf->__VactTriggeredAcc[__Vi0] = 0;
    }
    vlSelf->__Vtrigprevexpr___TOP__tb_sha256_public__DOT__clk__0 = 0;
    vlSelf->__Vtrigprevexpr___TOP__tb_sha256_public__DOT__reset_n__0 = 0;
    for (int __Vi0 = 0; __Vi0 < 1; ++__Vi0) {
        vlSelf->__VnbaTriggered[__Vi0] = 0;
    }
    vlSelf->__Vi = 0;
}
