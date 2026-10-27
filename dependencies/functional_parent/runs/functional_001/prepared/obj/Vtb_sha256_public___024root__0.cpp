// Verilated -*- C++ -*-
// DESCRIPTION: Verilator output: Design implementation internals
// See Vtb_sha256_public.h for the primary calling header

#include "Vtb_sha256_public__pch.h"

VlCoroutine Vtb_sha256_public___024root___eval_initial__TOP__Vtiming__0(Vtb_sha256_public___024root* vlSelf);
VlCoroutine Vtb_sha256_public___024root___eval_initial__TOP__Vtiming__1(Vtb_sha256_public___024root* vlSelf);
VlCoroutine Vtb_sha256_public___024root___eval_initial__TOP__Vtiming__2(Vtb_sha256_public___024root* vlSelf);

void Vtb_sha256_public___024root___eval_initial(Vtb_sha256_public___024root* vlSelf) {
    VL_DEBUG_IF(VL_DBG_MSGF("+    Vtb_sha256_public___024root___eval_initial\n"); );
    Vtb_sha256_public__Syms* const __restrict vlSymsp VL_ATTR_UNUSED = vlSelf->vlSymsp;
    auto& vlSelfRef = std::ref(*vlSelf).get();
    // Body
    Vtb_sha256_public___024root___eval_initial__TOP__Vtiming__0(vlSelf);
    Vtb_sha256_public___024root___eval_initial__TOP__Vtiming__1(vlSelf);
    Vtb_sha256_public___024root___eval_initial__TOP__Vtiming__2(vlSelf);
}

void Vtb_sha256_public___024root____VbeforeTrig_h8ad51a32__0(Vtb_sha256_public___024root* vlSelf, const char* __VeventDescription);
void Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(Vtb_sha256_public___024root* vlSelf, const char* __VeventDescription);
extern const VlWide<16>/*511:0*/ Vtb_sha256_public__ConstPool__CONST_h93e1b771_0;
extern const VlWide<8>/*255:0*/ Vtb_sha256_public__ConstPool__CONST_h9e67c271_0;

VlCoroutine Vtb_sha256_public___024root___eval_initial__TOP__Vtiming__0(Vtb_sha256_public___024root* vlSelf) {
    VL_DEBUG_IF(VL_DBG_MSGF("+    Vtb_sha256_public___024root___eval_initial__TOP__Vtiming__0\n"); );
    Vtb_sha256_public__Syms* const __restrict vlSymsp VL_ATTR_UNUSED = vlSelf->vlSymsp;
    auto& vlSelfRef = std::ref(*vlSelf).get();
    // Locals
    IData/*31:0*/ tb_sha256_public__DOT____Vlvbound_hc179f4f5__0;
    tb_sha256_public__DOT____Vlvbound_hc179f4f5__0 = 0;
    VlWide<16>/*511:0*/ tb_sha256_public__DOT____Vlvbound_h51009b81__0;
    VL_ZERO_W(512, tb_sha256_public__DOT____Vlvbound_h51009b81__0);
    IData/*31:0*/ tb_sha256_public__DOT____VlemExpr_0;
    IData/*31:0*/ tb_sha256_public__DOT__fd;
    tb_sha256_public__DOT__fd = 0;
    IData/*31:0*/ tb_sha256_public__DOT__scan;
    tb_sha256_public__DOT__scan = 0;
    IData/*31:0*/ tb_sha256_public__DOT__i;
    tb_sha256_public__DOT__i = 0;
    IData/*31:0*/ tb_sha256_public__DOT__unnamedblk1_3__DOT____Vrepeat2;
    tb_sha256_public__DOT__unnamedblk1_3__DOT____Vrepeat2 = 0;
    IData/*31:0*/ tb_sha256_public__DOT__unnamedblk1_4__DOT____Vrepeat3;
    tb_sha256_public__DOT__unnamedblk1_4__DOT____Vrepeat3 = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__basic_protocol__6__n;
    __Vtask_tb_sha256_public__DOT__basic_protocol__6__n = 0;
    CData/*7:0*/ __Vtask_tb_sha256_public__DOT__expect_read__7__a;
    __Vtask_tb_sha256_public__DOT__expect_read__7__a = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__expect_read__7__expected;
    __Vtask_tb_sha256_public__DOT__expect_read__7__expected = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__expect_read__7__actual;
    __Vtask_tb_sha256_public__DOT__expect_read__7__actual = 0;
    CData/*7:0*/ __Vtask_tb_sha256_public__DOT__bus_read__8__a;
    __Vtask_tb_sha256_public__DOT__bus_read__8__a = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__bus_read__8__data;
    __Vtask_tb_sha256_public__DOT__bus_read__8__data = 0;
    CData/*7:0*/ __Vtask_tb_sha256_public__DOT__expect_read__10__a;
    __Vtask_tb_sha256_public__DOT__expect_read__10__a = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__expect_read__10__expected;
    __Vtask_tb_sha256_public__DOT__expect_read__10__expected = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__expect_read__10__actual;
    __Vtask_tb_sha256_public__DOT__expect_read__10__actual = 0;
    CData/*7:0*/ __Vtask_tb_sha256_public__DOT__bus_read__11__a;
    __Vtask_tb_sha256_public__DOT__bus_read__11__a = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__bus_read__11__data;
    __Vtask_tb_sha256_public__DOT__bus_read__11__data = 0;
    CData/*7:0*/ __Vtask_tb_sha256_public__DOT__expect_read__13__a;
    __Vtask_tb_sha256_public__DOT__expect_read__13__a = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__expect_read__13__expected;
    __Vtask_tb_sha256_public__DOT__expect_read__13__expected = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__expect_read__13__actual;
    __Vtask_tb_sha256_public__DOT__expect_read__13__actual = 0;
    CData/*7:0*/ __Vtask_tb_sha256_public__DOT__bus_read__14__a;
    __Vtask_tb_sha256_public__DOT__bus_read__14__a = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__bus_read__14__data;
    __Vtask_tb_sha256_public__DOT__bus_read__14__data = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__check_reset_registers__17__n;
    __Vtask_tb_sha256_public__DOT__check_reset_registers__17__n = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__check_reset_registers__17__status;
    __Vtask_tb_sha256_public__DOT__check_reset_registers__17__status = 0;
    CData/*7:0*/ __Vtask_tb_sha256_public__DOT__expect_read__18__a;
    __Vtask_tb_sha256_public__DOT__expect_read__18__a = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__expect_read__18__expected;
    __Vtask_tb_sha256_public__DOT__expect_read__18__expected = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__expect_read__18__actual;
    __Vtask_tb_sha256_public__DOT__expect_read__18__actual = 0;
    CData/*7:0*/ __Vtask_tb_sha256_public__DOT__bus_read__19__a;
    __Vtask_tb_sha256_public__DOT__bus_read__19__a = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__bus_read__19__data;
    __Vtask_tb_sha256_public__DOT__bus_read__19__data = 0;
    CData/*7:0*/ __Vtask_tb_sha256_public__DOT__expect_read__21__a;
    __Vtask_tb_sha256_public__DOT__expect_read__21__a = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__expect_read__21__expected;
    __Vtask_tb_sha256_public__DOT__expect_read__21__expected = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__expect_read__21__actual;
    __Vtask_tb_sha256_public__DOT__expect_read__21__actual = 0;
    CData/*7:0*/ __Vtask_tb_sha256_public__DOT__bus_read__22__a;
    __Vtask_tb_sha256_public__DOT__bus_read__22__a = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__bus_read__22__data;
    __Vtask_tb_sha256_public__DOT__bus_read__22__data = 0;
    CData/*7:0*/ __Vtask_tb_sha256_public__DOT__expect_read__24__a;
    __Vtask_tb_sha256_public__DOT__expect_read__24__a = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__expect_read__24__expected;
    __Vtask_tb_sha256_public__DOT__expect_read__24__expected = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__expect_read__24__actual;
    __Vtask_tb_sha256_public__DOT__expect_read__24__actual = 0;
    CData/*7:0*/ __Vtask_tb_sha256_public__DOT__bus_read__25__a;
    __Vtask_tb_sha256_public__DOT__bus_read__25__a = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__bus_read__25__data;
    __Vtask_tb_sha256_public__DOT__bus_read__25__data = 0;
    CData/*7:0*/ __Vtask_tb_sha256_public__DOT__bus_read__27__a;
    __Vtask_tb_sha256_public__DOT__bus_read__27__a = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__bus_read__27__data;
    __Vtask_tb_sha256_public__DOT__bus_read__27__data = 0;
    CData/*7:0*/ __Vtask_tb_sha256_public__DOT__expect_read__33__a;
    __Vtask_tb_sha256_public__DOT__expect_read__33__a = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__expect_read__33__expected;
    __Vtask_tb_sha256_public__DOT__expect_read__33__expected = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__expect_read__33__actual;
    __Vtask_tb_sha256_public__DOT__expect_read__33__actual = 0;
    CData/*7:0*/ __Vtask_tb_sha256_public__DOT__bus_read__34__a;
    __Vtask_tb_sha256_public__DOT__bus_read__34__a = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__bus_read__34__data;
    __Vtask_tb_sha256_public__DOT__bus_read__34__data = 0;
    CData/*7:0*/ __Vtask_tb_sha256_public__DOT__expect_read__36__a;
    __Vtask_tb_sha256_public__DOT__expect_read__36__a = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__expect_read__36__expected;
    __Vtask_tb_sha256_public__DOT__expect_read__36__expected = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__expect_read__36__actual;
    __Vtask_tb_sha256_public__DOT__expect_read__36__actual = 0;
    CData/*7:0*/ __Vtask_tb_sha256_public__DOT__bus_read__37__a;
    __Vtask_tb_sha256_public__DOT__bus_read__37__a = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__bus_read__37__data;
    __Vtask_tb_sha256_public__DOT__bus_read__37__data = 0;
    CData/*7:0*/ __Vtask_tb_sha256_public__DOT__expect_read__40__a;
    __Vtask_tb_sha256_public__DOT__expect_read__40__a = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__expect_read__40__expected;
    __Vtask_tb_sha256_public__DOT__expect_read__40__expected = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__expect_read__40__actual;
    __Vtask_tb_sha256_public__DOT__expect_read__40__actual = 0;
    CData/*7:0*/ __Vtask_tb_sha256_public__DOT__bus_read__41__a;
    __Vtask_tb_sha256_public__DOT__bus_read__41__a = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__bus_read__41__data;
    __Vtask_tb_sha256_public__DOT__bus_read__41__data = 0;
    CData/*7:0*/ __Vtask_tb_sha256_public__DOT__expect_read__43__a;
    __Vtask_tb_sha256_public__DOT__expect_read__43__a = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__expect_read__43__expected;
    __Vtask_tb_sha256_public__DOT__expect_read__43__expected = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__expect_read__43__actual;
    __Vtask_tb_sha256_public__DOT__expect_read__43__actual = 0;
    CData/*7:0*/ __Vtask_tb_sha256_public__DOT__bus_read__44__a;
    __Vtask_tb_sha256_public__DOT__bus_read__44__a = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__bus_read__44__data;
    __Vtask_tb_sha256_public__DOT__bus_read__44__data = 0;
    CData/*7:0*/ __Vtask_tb_sha256_public__DOT__expect_read__46__a;
    __Vtask_tb_sha256_public__DOT__expect_read__46__a = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__expect_read__46__expected;
    __Vtask_tb_sha256_public__DOT__expect_read__46__expected = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__expect_read__46__actual;
    __Vtask_tb_sha256_public__DOT__expect_read__46__actual = 0;
    CData/*7:0*/ __Vtask_tb_sha256_public__DOT__bus_read__47__a;
    __Vtask_tb_sha256_public__DOT__bus_read__47__a = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__bus_read__47__data;
    __Vtask_tb_sha256_public__DOT__bus_read__47__data = 0;
    CData/*7:0*/ __Vtask_tb_sha256_public__DOT__expect_read__49__a;
    __Vtask_tb_sha256_public__DOT__expect_read__49__a = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__expect_read__49__expected;
    __Vtask_tb_sha256_public__DOT__expect_read__49__expected = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__expect_read__49__actual;
    __Vtask_tb_sha256_public__DOT__expect_read__49__actual = 0;
    CData/*7:0*/ __Vtask_tb_sha256_public__DOT__bus_read__50__a;
    __Vtask_tb_sha256_public__DOT__bus_read__50__a = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__bus_read__50__data;
    __Vtask_tb_sha256_public__DOT__bus_read__50__data = 0;
    CData/*7:0*/ __Vtask_tb_sha256_public__DOT__bus_write__52__a;
    __Vtask_tb_sha256_public__DOT__bus_write__52__a = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__bus_write__52__data;
    __Vtask_tb_sha256_public__DOT__bus_write__52__data = 0;
    CData/*7:0*/ __Vtask_tb_sha256_public__DOT__bus_write__54__a;
    __Vtask_tb_sha256_public__DOT__bus_write__54__a = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__bus_write__54__data;
    __Vtask_tb_sha256_public__DOT__bus_write__54__data = 0;
    CData/*7:0*/ __Vtask_tb_sha256_public__DOT__expect_read__56__a;
    __Vtask_tb_sha256_public__DOT__expect_read__56__a = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__expect_read__56__expected;
    __Vtask_tb_sha256_public__DOT__expect_read__56__expected = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__expect_read__56__actual;
    __Vtask_tb_sha256_public__DOT__expect_read__56__actual = 0;
    CData/*7:0*/ __Vtask_tb_sha256_public__DOT__bus_read__57__a;
    __Vtask_tb_sha256_public__DOT__bus_read__57__a = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__bus_read__57__data;
    __Vtask_tb_sha256_public__DOT__bus_read__57__data = 0;
    CData/*7:0*/ __Vtask_tb_sha256_public__DOT__expect_read__59__a;
    __Vtask_tb_sha256_public__DOT__expect_read__59__a = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__expect_read__59__expected;
    __Vtask_tb_sha256_public__DOT__expect_read__59__expected = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__expect_read__59__actual;
    __Vtask_tb_sha256_public__DOT__expect_read__59__actual = 0;
    CData/*7:0*/ __Vtask_tb_sha256_public__DOT__bus_read__60__a;
    __Vtask_tb_sha256_public__DOT__bus_read__60__a = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__bus_read__60__data;
    __Vtask_tb_sha256_public__DOT__bus_read__60__data = 0;
    CData/*7:0*/ __Vtask_tb_sha256_public__DOT__bus_write__63__a;
    __Vtask_tb_sha256_public__DOT__bus_write__63__a = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__bus_write__63__data;
    __Vtask_tb_sha256_public__DOT__bus_write__63__data = 0;
    CData/*7:0*/ __Vtask_tb_sha256_public__DOT__expect_read__65__a;
    __Vtask_tb_sha256_public__DOT__expect_read__65__a = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__expect_read__65__expected;
    __Vtask_tb_sha256_public__DOT__expect_read__65__expected = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__expect_read__65__actual;
    __Vtask_tb_sha256_public__DOT__expect_read__65__actual = 0;
    CData/*7:0*/ __Vtask_tb_sha256_public__DOT__bus_read__66__a;
    __Vtask_tb_sha256_public__DOT__bus_read__66__a = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__bus_read__66__data;
    __Vtask_tb_sha256_public__DOT__bus_read__66__data = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__external_reset__69__tb_sha256_public__DOT__unnamedblk1_1__DOT____Vrepeat0;
    __Vtask_tb_sha256_public__DOT__external_reset__69__tb_sha256_public__DOT__unnamedblk1_1__DOT____Vrepeat0 = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__external_reset__69__tb_sha256_public__DOT__unnamedblk1_2__DOT____Vrepeat1;
    __Vtask_tb_sha256_public__DOT__external_reset__69__tb_sha256_public__DOT__unnamedblk1_2__DOT____Vrepeat1 = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__check_reset_registers__71__n;
    __Vtask_tb_sha256_public__DOT__check_reset_registers__71__n = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__check_reset_registers__71__status;
    __Vtask_tb_sha256_public__DOT__check_reset_registers__71__status = 0;
    CData/*7:0*/ __Vtask_tb_sha256_public__DOT__expect_read__72__a;
    __Vtask_tb_sha256_public__DOT__expect_read__72__a = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__expect_read__72__expected;
    __Vtask_tb_sha256_public__DOT__expect_read__72__expected = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__expect_read__72__actual;
    __Vtask_tb_sha256_public__DOT__expect_read__72__actual = 0;
    CData/*7:0*/ __Vtask_tb_sha256_public__DOT__bus_read__73__a;
    __Vtask_tb_sha256_public__DOT__bus_read__73__a = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__bus_read__73__data;
    __Vtask_tb_sha256_public__DOT__bus_read__73__data = 0;
    CData/*7:0*/ __Vtask_tb_sha256_public__DOT__expect_read__75__a;
    __Vtask_tb_sha256_public__DOT__expect_read__75__a = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__expect_read__75__expected;
    __Vtask_tb_sha256_public__DOT__expect_read__75__expected = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__expect_read__75__actual;
    __Vtask_tb_sha256_public__DOT__expect_read__75__actual = 0;
    CData/*7:0*/ __Vtask_tb_sha256_public__DOT__bus_read__76__a;
    __Vtask_tb_sha256_public__DOT__bus_read__76__a = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__bus_read__76__data;
    __Vtask_tb_sha256_public__DOT__bus_read__76__data = 0;
    CData/*7:0*/ __Vtask_tb_sha256_public__DOT__expect_read__78__a;
    __Vtask_tb_sha256_public__DOT__expect_read__78__a = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__expect_read__78__expected;
    __Vtask_tb_sha256_public__DOT__expect_read__78__expected = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__expect_read__78__actual;
    __Vtask_tb_sha256_public__DOT__expect_read__78__actual = 0;
    CData/*7:0*/ __Vtask_tb_sha256_public__DOT__bus_read__79__a;
    __Vtask_tb_sha256_public__DOT__bus_read__79__a = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__bus_read__79__data;
    __Vtask_tb_sha256_public__DOT__bus_read__79__data = 0;
    CData/*7:0*/ __Vtask_tb_sha256_public__DOT__bus_read__81__a;
    __Vtask_tb_sha256_public__DOT__bus_read__81__a = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__bus_read__81__data;
    __Vtask_tb_sha256_public__DOT__bus_read__81__data = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__idle__85__count;
    __Vtask_tb_sha256_public__DOT__idle__85__count = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__idle__85__n;
    __Vtask_tb_sha256_public__DOT__idle__85__n = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__external_reset__86__tb_sha256_public__DOT__unnamedblk1_1__DOT____Vrepeat0;
    __Vtask_tb_sha256_public__DOT__external_reset__86__tb_sha256_public__DOT__unnamedblk1_1__DOT____Vrepeat0 = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__external_reset__86__tb_sha256_public__DOT__unnamedblk1_2__DOT____Vrepeat1;
    __Vtask_tb_sha256_public__DOT__external_reset__86__tb_sha256_public__DOT__unnamedblk1_2__DOT____Vrepeat1 = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__check_reset_registers__88__n;
    __Vtask_tb_sha256_public__DOT__check_reset_registers__88__n = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__check_reset_registers__88__status;
    __Vtask_tb_sha256_public__DOT__check_reset_registers__88__status = 0;
    CData/*7:0*/ __Vtask_tb_sha256_public__DOT__expect_read__89__a;
    __Vtask_tb_sha256_public__DOT__expect_read__89__a = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__expect_read__89__expected;
    __Vtask_tb_sha256_public__DOT__expect_read__89__expected = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__expect_read__89__actual;
    __Vtask_tb_sha256_public__DOT__expect_read__89__actual = 0;
    CData/*7:0*/ __Vtask_tb_sha256_public__DOT__bus_read__90__a;
    __Vtask_tb_sha256_public__DOT__bus_read__90__a = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__bus_read__90__data;
    __Vtask_tb_sha256_public__DOT__bus_read__90__data = 0;
    CData/*7:0*/ __Vtask_tb_sha256_public__DOT__expect_read__92__a;
    __Vtask_tb_sha256_public__DOT__expect_read__92__a = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__expect_read__92__expected;
    __Vtask_tb_sha256_public__DOT__expect_read__92__expected = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__expect_read__92__actual;
    __Vtask_tb_sha256_public__DOT__expect_read__92__actual = 0;
    CData/*7:0*/ __Vtask_tb_sha256_public__DOT__bus_read__93__a;
    __Vtask_tb_sha256_public__DOT__bus_read__93__a = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__bus_read__93__data;
    __Vtask_tb_sha256_public__DOT__bus_read__93__data = 0;
    CData/*7:0*/ __Vtask_tb_sha256_public__DOT__expect_read__95__a;
    __Vtask_tb_sha256_public__DOT__expect_read__95__a = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__expect_read__95__expected;
    __Vtask_tb_sha256_public__DOT__expect_read__95__expected = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__expect_read__95__actual;
    __Vtask_tb_sha256_public__DOT__expect_read__95__actual = 0;
    CData/*7:0*/ __Vtask_tb_sha256_public__DOT__bus_read__96__a;
    __Vtask_tb_sha256_public__DOT__bus_read__96__a = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__bus_read__96__data;
    __Vtask_tb_sha256_public__DOT__bus_read__96__data = 0;
    CData/*7:0*/ __Vtask_tb_sha256_public__DOT__bus_read__98__a;
    __Vtask_tb_sha256_public__DOT__bus_read__98__a = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__bus_read__98__data;
    __Vtask_tb_sha256_public__DOT__bus_read__98__data = 0;
    VlWide<16>/*511:0*/ __Vtask_tb_sha256_public__DOT__load_block__101__block_value;
    VL_ZERO_W(512, __Vtask_tb_sha256_public__DOT__load_block__101__block_value);
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__load_block__101__n;
    __Vtask_tb_sha256_public__DOT__load_block__101__n = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__load_block__101__word_value;
    __Vtask_tb_sha256_public__DOT__load_block__101__word_value = 0;
    CData/*7:0*/ __Vtask_tb_sha256_public__DOT__bus_write__102__a;
    __Vtask_tb_sha256_public__DOT__bus_write__102__a = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__bus_write__102__data;
    __Vtask_tb_sha256_public__DOT__bus_write__102__data = 0;
    CData/*7:0*/ __Vtask_tb_sha256_public__DOT__bus_read__104__a;
    __Vtask_tb_sha256_public__DOT__bus_read__104__a = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__bus_read__104__data;
    __Vtask_tb_sha256_public__DOT__bus_read__104__data = 0;
    CData/*7:0*/ __Vtask_tb_sha256_public__DOT__bus_write__106__a;
    __Vtask_tb_sha256_public__DOT__bus_write__106__a = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__bus_write__106__data;
    __Vtask_tb_sha256_public__DOT__bus_write__106__data = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__accepted__108__start;
    __Vtask_tb_sha256_public__DOT__accepted__108__start = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__accepted__108__status;
    __Vtask_tb_sha256_public__DOT__accepted__108__status = 0;
    CData/*7:0*/ __Vtask_tb_sha256_public__DOT__bus_read__110__a;
    __Vtask_tb_sha256_public__DOT__bus_read__110__a = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__bus_read__110__data;
    __Vtask_tb_sha256_public__DOT__bus_read__110__data = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__idle__113__count;
    __Vtask_tb_sha256_public__DOT__idle__113__count = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__idle__113__n;
    __Vtask_tb_sha256_public__DOT__idle__113__n = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__external_reset__114__tb_sha256_public__DOT__unnamedblk1_1__DOT____Vrepeat0;
    __Vtask_tb_sha256_public__DOT__external_reset__114__tb_sha256_public__DOT__unnamedblk1_1__DOT____Vrepeat0 = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__external_reset__114__tb_sha256_public__DOT__unnamedblk1_2__DOT____Vrepeat1;
    __Vtask_tb_sha256_public__DOT__external_reset__114__tb_sha256_public__DOT__unnamedblk1_2__DOT____Vrepeat1 = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__check_reset_registers__116__n;
    __Vtask_tb_sha256_public__DOT__check_reset_registers__116__n = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__check_reset_registers__116__status;
    __Vtask_tb_sha256_public__DOT__check_reset_registers__116__status = 0;
    CData/*7:0*/ __Vtask_tb_sha256_public__DOT__expect_read__117__a;
    __Vtask_tb_sha256_public__DOT__expect_read__117__a = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__expect_read__117__expected;
    __Vtask_tb_sha256_public__DOT__expect_read__117__expected = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__expect_read__117__actual;
    __Vtask_tb_sha256_public__DOT__expect_read__117__actual = 0;
    CData/*7:0*/ __Vtask_tb_sha256_public__DOT__bus_read__118__a;
    __Vtask_tb_sha256_public__DOT__bus_read__118__a = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__bus_read__118__data;
    __Vtask_tb_sha256_public__DOT__bus_read__118__data = 0;
    CData/*7:0*/ __Vtask_tb_sha256_public__DOT__expect_read__120__a;
    __Vtask_tb_sha256_public__DOT__expect_read__120__a = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__expect_read__120__expected;
    __Vtask_tb_sha256_public__DOT__expect_read__120__expected = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__expect_read__120__actual;
    __Vtask_tb_sha256_public__DOT__expect_read__120__actual = 0;
    CData/*7:0*/ __Vtask_tb_sha256_public__DOT__bus_read__121__a;
    __Vtask_tb_sha256_public__DOT__bus_read__121__a = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__bus_read__121__data;
    __Vtask_tb_sha256_public__DOT__bus_read__121__data = 0;
    CData/*7:0*/ __Vtask_tb_sha256_public__DOT__expect_read__123__a;
    __Vtask_tb_sha256_public__DOT__expect_read__123__a = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__expect_read__123__expected;
    __Vtask_tb_sha256_public__DOT__expect_read__123__expected = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__expect_read__123__actual;
    __Vtask_tb_sha256_public__DOT__expect_read__123__actual = 0;
    CData/*7:0*/ __Vtask_tb_sha256_public__DOT__bus_read__124__a;
    __Vtask_tb_sha256_public__DOT__bus_read__124__a = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__bus_read__124__data;
    __Vtask_tb_sha256_public__DOT__bus_read__124__data = 0;
    CData/*7:0*/ __Vtask_tb_sha256_public__DOT__bus_read__126__a;
    __Vtask_tb_sha256_public__DOT__bus_read__126__a = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__bus_read__126__data;
    __Vtask_tb_sha256_public__DOT__bus_read__126__data = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__external_reset__129__tb_sha256_public__DOT__unnamedblk1_1__DOT____Vrepeat0;
    __Vtask_tb_sha256_public__DOT__external_reset__129__tb_sha256_public__DOT__unnamedblk1_1__DOT____Vrepeat0 = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__external_reset__129__tb_sha256_public__DOT__unnamedblk1_2__DOT____Vrepeat1;
    __Vtask_tb_sha256_public__DOT__external_reset__129__tb_sha256_public__DOT__unnamedblk1_2__DOT____Vrepeat1 = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__check_reset_registers__131__n;
    __Vtask_tb_sha256_public__DOT__check_reset_registers__131__n = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__check_reset_registers__131__status;
    __Vtask_tb_sha256_public__DOT__check_reset_registers__131__status = 0;
    CData/*7:0*/ __Vtask_tb_sha256_public__DOT__expect_read__132__a;
    __Vtask_tb_sha256_public__DOT__expect_read__132__a = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__expect_read__132__expected;
    __Vtask_tb_sha256_public__DOT__expect_read__132__expected = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__expect_read__132__actual;
    __Vtask_tb_sha256_public__DOT__expect_read__132__actual = 0;
    CData/*7:0*/ __Vtask_tb_sha256_public__DOT__bus_read__133__a;
    __Vtask_tb_sha256_public__DOT__bus_read__133__a = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__bus_read__133__data;
    __Vtask_tb_sha256_public__DOT__bus_read__133__data = 0;
    CData/*7:0*/ __Vtask_tb_sha256_public__DOT__expect_read__135__a;
    __Vtask_tb_sha256_public__DOT__expect_read__135__a = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__expect_read__135__expected;
    __Vtask_tb_sha256_public__DOT__expect_read__135__expected = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__expect_read__135__actual;
    __Vtask_tb_sha256_public__DOT__expect_read__135__actual = 0;
    CData/*7:0*/ __Vtask_tb_sha256_public__DOT__bus_read__136__a;
    __Vtask_tb_sha256_public__DOT__bus_read__136__a = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__bus_read__136__data;
    __Vtask_tb_sha256_public__DOT__bus_read__136__data = 0;
    CData/*7:0*/ __Vtask_tb_sha256_public__DOT__expect_read__138__a;
    __Vtask_tb_sha256_public__DOT__expect_read__138__a = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__expect_read__138__expected;
    __Vtask_tb_sha256_public__DOT__expect_read__138__expected = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__expect_read__138__actual;
    __Vtask_tb_sha256_public__DOT__expect_read__138__actual = 0;
    CData/*7:0*/ __Vtask_tb_sha256_public__DOT__bus_read__139__a;
    __Vtask_tb_sha256_public__DOT__bus_read__139__a = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__bus_read__139__data;
    __Vtask_tb_sha256_public__DOT__bus_read__139__data = 0;
    CData/*7:0*/ __Vtask_tb_sha256_public__DOT__bus_read__141__a;
    __Vtask_tb_sha256_public__DOT__bus_read__141__a = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__bus_read__141__data;
    __Vtask_tb_sha256_public__DOT__bus_read__141__data = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__idle__145__count;
    __Vtask_tb_sha256_public__DOT__idle__145__count = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__idle__145__n;
    __Vtask_tb_sha256_public__DOT__idle__145__n = 0;
    VlWide<16>/*511:0*/ __Vtask_tb_sha256_public__DOT__load_block__146__block_value;
    VL_ZERO_W(512, __Vtask_tb_sha256_public__DOT__load_block__146__block_value);
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__load_block__146__n;
    __Vtask_tb_sha256_public__DOT__load_block__146__n = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__load_block__146__word_value;
    __Vtask_tb_sha256_public__DOT__load_block__146__word_value = 0;
    CData/*7:0*/ __Vtask_tb_sha256_public__DOT__bus_write__147__a;
    __Vtask_tb_sha256_public__DOT__bus_write__147__a = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__bus_write__147__data;
    __Vtask_tb_sha256_public__DOT__bus_write__147__data = 0;
    CData/*7:0*/ __Vtask_tb_sha256_public__DOT__bus_read__149__a;
    __Vtask_tb_sha256_public__DOT__bus_read__149__a = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__bus_read__149__data;
    __Vtask_tb_sha256_public__DOT__bus_read__149__data = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__command_block__151__block_index;
    __Vtask_tb_sha256_public__DOT__command_block__151__block_index = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__command_block__151__start;
    __Vtask_tb_sha256_public__DOT__command_block__151__start = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__command_block__151__status;
    __Vtask_tb_sha256_public__DOT__command_block__151__status = 0;
    CData/*7:0*/ __Vtask_tb_sha256_public__DOT__bus_write__152__a;
    __Vtask_tb_sha256_public__DOT__bus_write__152__a = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__bus_write__152__data;
    __Vtask_tb_sha256_public__DOT__bus_write__152__data = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__accepted__154__start;
    __Vtask_tb_sha256_public__DOT__accepted__154__start = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__accepted__154__status;
    __Vtask_tb_sha256_public__DOT__accepted__154__status = 0;
    CData/*7:0*/ __Vtask_tb_sha256_public__DOT__bus_read__156__a;
    __Vtask_tb_sha256_public__DOT__bus_read__156__a = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__bus_read__156__data;
    __Vtask_tb_sha256_public__DOT__bus_read__156__data = 0;
    CData/*7:0*/ __Vtask_tb_sha256_public__DOT__bus_read__160__a;
    __Vtask_tb_sha256_public__DOT__bus_read__160__a = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__bus_read__160__data;
    __Vtask_tb_sha256_public__DOT__bus_read__160__data = 0;
    CData/*7:0*/ __Vtask_tb_sha256_public__DOT__bus_read__162__a;
    __Vtask_tb_sha256_public__DOT__bus_read__162__a = 0;
    IData/*31:0*/ __Vtask_tb_sha256_public__DOT__bus_read__162__data;
    __Vtask_tb_sha256_public__DOT__bus_read__162__data = 0;
    // Body
    tb_sha256_public__DOT____VlemExpr_0 = VL_VALUEPLUSARGS_INN(64, "vectors=%s"s, 
                                                               vlSelfRef.tb_sha256_public__DOT__vector_path);
    if (VL_UNLIKELY(((! tb_sha256_public__DOT____VlemExpr_0)))) {
        VL_WRITEF_NX("SHA_FUNC_FAIL code=vectors case=%0d missing_plusarg\n[%0t] %%Fatal: tb_sha256_public.sv:28: Assertion failed in %m: public-port SHA functional suite failed\n",4, 'M',vlSymsp->name(),"tb_sha256_public.fail", 'T',-9
                     , '~',32,vlSelfRef.tb_sha256_public__DOT__current_case
                     , '#',64,VL_TIME_UNITED_Q(1000));
        VL_STOP_MT("/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 28, "", false);
    }
    tb_sha256_public__DOT__fd = VL_FOPEN_NN(vlSelfRef.tb_sha256_public__DOT__vector_path
                                            , "r"s);
    ;
    if (VL_UNLIKELY(((0U == tb_sha256_public__DOT__fd)))) {
        VL_WRITEF_NX("SHA_FUNC_FAIL code=vectors case=%0d cannot_open\n[%0t] %%Fatal: tb_sha256_public.sv:28: Assertion failed in %m: public-port SHA functional suite failed\n",4, 'M',vlSymsp->name(),"tb_sha256_public.fail", 'T',-9
                     , '~',32,vlSelfRef.tb_sha256_public__DOT__current_case
                     , '#',64,VL_TIME_UNITED_Q(1000));
        VL_STOP_MT("/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 28, "", false);
    }
    tb_sha256_public__DOT__scan = VL_FSCANF_INX(tb_sha256_public__DOT__fd,"%d\n",1
                                                , '#',32,&(vlSelfRef.tb_sha256_public__DOT__total_cases)) ;
    if (VL_UNLIKELY(((((1U != tb_sha256_public__DOT__scan) 
                       | VL_GTES_III(32, 0U, vlSelfRef.tb_sha256_public__DOT__total_cases)) 
                      | VL_LTS_III(32, 0x000003e8U, vlSelfRef.tb_sha256_public__DOT__total_cases))))) {
        VL_WRITEF_NX("SHA_FUNC_FAIL code=vectors case=%0d bad_count\n[%0t] %%Fatal: tb_sha256_public.sv:28: Assertion failed in %m: public-port SHA functional suite failed\n",4, 'M',vlSymsp->name(),"tb_sha256_public.fail", 'T',-9
                     , '~',32,vlSelfRef.tb_sha256_public__DOT__current_case
                     , '#',64,VL_TIME_UNITED_Q(1000));
        VL_STOP_MT("/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 28, "", false);
    }
    VL_WRITEF_NX("SHA_FUNC_BEGIN cases=%0d\n",1, '~',32,vlSelfRef.tb_sha256_public__DOT__total_cases);
    co_await vlSelfRef.__VdlySched.delay(0x00000000000003e8ULL, 
                                         nullptr, "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                         164);
    vlSelfRef.tb_sha256_public__DOT__reset_n = 0U;
    tb_sha256_public__DOT__unnamedblk1_3__DOT____Vrepeat2 = 5U;
    while (VL_LTS_III(32, 0U, tb_sha256_public__DOT__unnamedblk1_3__DOT____Vrepeat2)) {
        Vtb_sha256_public___024root____VbeforeTrig_h8ad51a32__0(vlSelf, 
                                                                "@(posedge tb_sha256_public.clk)");
        co_await vlSelfRef.__VtrigSched_h8ad51a32__0.trigger(0U, 
                                                             nullptr, 
                                                             "@(posedge tb_sha256_public.clk)", 
                                                             "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                             165);
        tb_sha256_public__DOT__unnamedblk1_3__DOT____Vrepeat2 
            = (tb_sha256_public__DOT__unnamedblk1_3__DOT____Vrepeat2 
               - (IData)(1U));
    }
    Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                            "@(negedge tb_sha256_public.clk)");
    co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                         nullptr, 
                                                         "@(negedge tb_sha256_public.clk)", 
                                                         "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                         166);
    vlSelfRef.tb_sha256_public__DOT__reset_n = 1U;
    tb_sha256_public__DOT__unnamedblk1_4__DOT____Vrepeat3 = 2U;
    while (VL_LTS_III(32, 0U, tb_sha256_public__DOT__unnamedblk1_4__DOT____Vrepeat3)) {
        Vtb_sha256_public___024root____VbeforeTrig_h8ad51a32__0(vlSelf, 
                                                                "@(posedge tb_sha256_public.clk)");
        co_await vlSelfRef.__VtrigSched_h8ad51a32__0.trigger(0U, 
                                                             nullptr, 
                                                             "@(posedge tb_sha256_public.clk)", 
                                                             "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                             167);
        tb_sha256_public__DOT__unnamedblk1_4__DOT____Vrepeat3 
            = (tb_sha256_public__DOT__unnamedblk1_4__DOT____Vrepeat3 
               - (IData)(1U));
    }
    co_await vlSelfRef.__VdlySched.delay(0x00000000000003e8ULL, 
                                         nullptr, "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                         167);
    VL_WRITEF_NX("SHA_FUNC_RESET kind=boot\n",0);
    __Vtask_tb_sha256_public__DOT__basic_protocol__6__n = 0;
    __Vtask_tb_sha256_public__DOT__expect_read__7__expected = 0x73686132U;
    __Vtask_tb_sha256_public__DOT__expect_read__7__a = 0U;
    __Vtask_tb_sha256_public__DOT__expect_read__7__actual = 0;
    __Vtask_tb_sha256_public__DOT__bus_read__8__a = __Vtask_tb_sha256_public__DOT__expect_read__7__a;
    __Vtask_tb_sha256_public__DOT__bus_read__8__data = 0;
    Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                            "@(negedge tb_sha256_public.clk)");
    co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                         nullptr, 
                                                         "@(negedge tb_sha256_public.clk)", 
                                                         "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                         52);
    vlSelfRef.tb_sha256_public__DOT__cs = 1U;
    vlSelfRef.tb_sha256_public__DOT__we = 0U;
    vlSelfRef.tb_sha256_public__DOT__address = __Vtask_tb_sha256_public__DOT__bus_read__8__a;
    vlSelfRef.tb_sha256_public__DOT__write_data = 0U;
    Vtb_sha256_public___024root____VbeforeTrig_h8ad51a32__0(vlSelf, 
                                                            "@(posedge tb_sha256_public.clk)");
    co_await vlSelfRef.__VtrigSched_h8ad51a32__0.trigger(0U, 
                                                         nullptr, 
                                                         "@(posedge tb_sha256_public.clk)", 
                                                         "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                         53);
    co_await vlSelfRef.__VdlySched.delay(0x00000000000003e8ULL, 
                                         nullptr, "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                         53);
    __Vtask_tb_sha256_public__DOT__bus_read__8__data 
        = vlSelfRef.tb_sha256_public__DOT__dut__DOT__tmp_read_data;
    Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                            "@(negedge tb_sha256_public.clk)");
    co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                         nullptr, 
                                                         "@(negedge tb_sha256_public.clk)", 
                                                         "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                         55);
    vlSelfRef.tb_sha256_public__DOT__cs = 0U;
    vlSelfRef.tb_sha256_public__DOT__address = 0U;
    __Vtask_tb_sha256_public__DOT__expect_read__7__actual 
        = __Vtask_tb_sha256_public__DOT__bus_read__8__data;
    if (VL_UNLIKELY(((__Vtask_tb_sha256_public__DOT__expect_read__7__actual 
                      != __Vtask_tb_sha256_public__DOT__expect_read__7__expected)))) {
        VL_SFORMAT_NX(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__9__detail
                      ,"address=%02x expected=%08x observed=%08x",3
                      , '#',8,__Vtask_tb_sha256_public__DOT__expect_read__7__a
                      , '#',32,__Vtask_tb_sha256_public__DOT__expect_read__7__expected
                      , '#',32,__Vtask_tb_sha256_public__DOT__expect_read__7__actual);
        vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__9__code = "register"s;
        VL_WRITEF_NX("SHA_FUNC_FAIL code=%s case=%0d %s\n[%0t] %%Fatal: tb_sha256_public.sv:28: Assertion failed in %m: public-port SHA functional suite failed\n",6, 'M',vlSymsp->name(),"tb_sha256_public.fail", 'T',-9
                     , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__9__code)
                     , '~',32,vlSelfRef.tb_sha256_public__DOT__current_case
                     , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__9__detail)
                     , '#',64,VL_TIME_UNITED_Q(1000));
        VL_STOP_MT("/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 28, "", false);
    }
    __Vtask_tb_sha256_public__DOT__expect_read__10__expected = 0x2d323536U;
    __Vtask_tb_sha256_public__DOT__expect_read__10__a = 1U;
    __Vtask_tb_sha256_public__DOT__expect_read__10__actual = 0;
    __Vtask_tb_sha256_public__DOT__bus_read__11__a 
        = __Vtask_tb_sha256_public__DOT__expect_read__10__a;
    __Vtask_tb_sha256_public__DOT__bus_read__11__data = 0;
    Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                            "@(negedge tb_sha256_public.clk)");
    co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                         nullptr, 
                                                         "@(negedge tb_sha256_public.clk)", 
                                                         "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                         52);
    vlSelfRef.tb_sha256_public__DOT__cs = 1U;
    vlSelfRef.tb_sha256_public__DOT__we = 0U;
    vlSelfRef.tb_sha256_public__DOT__address = __Vtask_tb_sha256_public__DOT__bus_read__11__a;
    vlSelfRef.tb_sha256_public__DOT__write_data = 0U;
    Vtb_sha256_public___024root____VbeforeTrig_h8ad51a32__0(vlSelf, 
                                                            "@(posedge tb_sha256_public.clk)");
    co_await vlSelfRef.__VtrigSched_h8ad51a32__0.trigger(0U, 
                                                         nullptr, 
                                                         "@(posedge tb_sha256_public.clk)", 
                                                         "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                         53);
    co_await vlSelfRef.__VdlySched.delay(0x00000000000003e8ULL, 
                                         nullptr, "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                         53);
    __Vtask_tb_sha256_public__DOT__bus_read__11__data 
        = vlSelfRef.tb_sha256_public__DOT__dut__DOT__tmp_read_data;
    Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                            "@(negedge tb_sha256_public.clk)");
    co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                         nullptr, 
                                                         "@(negedge tb_sha256_public.clk)", 
                                                         "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                         55);
    vlSelfRef.tb_sha256_public__DOT__cs = 0U;
    vlSelfRef.tb_sha256_public__DOT__address = 0U;
    __Vtask_tb_sha256_public__DOT__expect_read__10__actual 
        = __Vtask_tb_sha256_public__DOT__bus_read__11__data;
    if (VL_UNLIKELY(((__Vtask_tb_sha256_public__DOT__expect_read__10__actual 
                      != __Vtask_tb_sha256_public__DOT__expect_read__10__expected)))) {
        VL_SFORMAT_NX(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__12__detail
                      ,"address=%02x expected=%08x observed=%08x",3
                      , '#',8,__Vtask_tb_sha256_public__DOT__expect_read__10__a
                      , '#',32,__Vtask_tb_sha256_public__DOT__expect_read__10__expected
                      , '#',32,__Vtask_tb_sha256_public__DOT__expect_read__10__actual);
        vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__12__code = "register"s;
        VL_WRITEF_NX("SHA_FUNC_FAIL code=%s case=%0d %s\n[%0t] %%Fatal: tb_sha256_public.sv:28: Assertion failed in %m: public-port SHA functional suite failed\n",6, 'M',vlSymsp->name(),"tb_sha256_public.fail", 'T',-9
                     , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__12__code)
                     , '~',32,vlSelfRef.tb_sha256_public__DOT__current_case
                     , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__12__detail)
                     , '#',64,VL_TIME_UNITED_Q(1000));
        VL_STOP_MT("/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 28, "", false);
    }
    __Vtask_tb_sha256_public__DOT__expect_read__13__expected = 0x312e3830U;
    __Vtask_tb_sha256_public__DOT__expect_read__13__a = 2U;
    __Vtask_tb_sha256_public__DOT__expect_read__13__actual = 0;
    __Vtask_tb_sha256_public__DOT__bus_read__14__a 
        = __Vtask_tb_sha256_public__DOT__expect_read__13__a;
    __Vtask_tb_sha256_public__DOT__bus_read__14__data = 0;
    Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                            "@(negedge tb_sha256_public.clk)");
    co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                         nullptr, 
                                                         "@(negedge tb_sha256_public.clk)", 
                                                         "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                         52);
    vlSelfRef.tb_sha256_public__DOT__cs = 1U;
    vlSelfRef.tb_sha256_public__DOT__we = 0U;
    vlSelfRef.tb_sha256_public__DOT__address = __Vtask_tb_sha256_public__DOT__bus_read__14__a;
    vlSelfRef.tb_sha256_public__DOT__write_data = 0U;
    Vtb_sha256_public___024root____VbeforeTrig_h8ad51a32__0(vlSelf, 
                                                            "@(posedge tb_sha256_public.clk)");
    co_await vlSelfRef.__VtrigSched_h8ad51a32__0.trigger(0U, 
                                                         nullptr, 
                                                         "@(posedge tb_sha256_public.clk)", 
                                                         "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                         53);
    co_await vlSelfRef.__VdlySched.delay(0x00000000000003e8ULL, 
                                         nullptr, "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                         53);
    __Vtask_tb_sha256_public__DOT__bus_read__14__data 
        = vlSelfRef.tb_sha256_public__DOT__dut__DOT__tmp_read_data;
    Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                            "@(negedge tb_sha256_public.clk)");
    co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                         nullptr, 
                                                         "@(negedge tb_sha256_public.clk)", 
                                                         "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                         55);
    vlSelfRef.tb_sha256_public__DOT__cs = 0U;
    vlSelfRef.tb_sha256_public__DOT__address = 0U;
    __Vtask_tb_sha256_public__DOT__expect_read__13__actual 
        = __Vtask_tb_sha256_public__DOT__bus_read__14__data;
    if (VL_UNLIKELY(((__Vtask_tb_sha256_public__DOT__expect_read__13__actual 
                      != __Vtask_tb_sha256_public__DOT__expect_read__13__expected)))) {
        VL_SFORMAT_NX(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__15__detail
                      ,"address=%02x expected=%08x observed=%08x",3
                      , '#',8,__Vtask_tb_sha256_public__DOT__expect_read__13__a
                      , '#',32,__Vtask_tb_sha256_public__DOT__expect_read__13__expected
                      , '#',32,__Vtask_tb_sha256_public__DOT__expect_read__13__actual);
        vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__15__code = "register"s;
        VL_WRITEF_NX("SHA_FUNC_FAIL code=%s case=%0d %s\n[%0t] %%Fatal: tb_sha256_public.sv:28: Assertion failed in %m: public-port SHA functional suite failed\n",6, 'M',vlSymsp->name(),"tb_sha256_public.fail", 'T',-9
                     , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__15__code)
                     , '~',32,vlSelfRef.tb_sha256_public__DOT__current_case
                     , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__15__detail)
                     , '#',64,VL_TIME_UNITED_Q(1000));
        VL_STOP_MT("/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 28, "", false);
    }
    vlSelfRef.__Vtask_tb_sha256_public__DOT__protocol__16__name = "identity"s;
    vlSelfRef.tb_sha256_public__DOT__protocol_count 
        = ((IData)(1U) + vlSelfRef.tb_sha256_public__DOT__protocol_count);
    VL_WRITEF_NX("SHA_FUNC_PROTOCOL name=%s\n",1, 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__protocol__16__name));
    __Vtask_tb_sha256_public__DOT__check_reset_registers__17__n = 0;
    __Vtask_tb_sha256_public__DOT__check_reset_registers__17__status = 0;
    __Vtask_tb_sha256_public__DOT__expect_read__18__expected = 4U;
    __Vtask_tb_sha256_public__DOT__expect_read__18__a = 8U;
    __Vtask_tb_sha256_public__DOT__expect_read__18__actual = 0;
    __Vtask_tb_sha256_public__DOT__bus_read__19__a 
        = __Vtask_tb_sha256_public__DOT__expect_read__18__a;
    __Vtask_tb_sha256_public__DOT__bus_read__19__data = 0;
    Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                            "@(negedge tb_sha256_public.clk)");
    co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                         nullptr, 
                                                         "@(negedge tb_sha256_public.clk)", 
                                                         "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                         52);
    vlSelfRef.tb_sha256_public__DOT__cs = 1U;
    vlSelfRef.tb_sha256_public__DOT__we = 0U;
    vlSelfRef.tb_sha256_public__DOT__address = __Vtask_tb_sha256_public__DOT__bus_read__19__a;
    vlSelfRef.tb_sha256_public__DOT__write_data = 0U;
    Vtb_sha256_public___024root____VbeforeTrig_h8ad51a32__0(vlSelf, 
                                                            "@(posedge tb_sha256_public.clk)");
    co_await vlSelfRef.__VtrigSched_h8ad51a32__0.trigger(0U, 
                                                         nullptr, 
                                                         "@(posedge tb_sha256_public.clk)", 
                                                         "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                         53);
    co_await vlSelfRef.__VdlySched.delay(0x00000000000003e8ULL, 
                                         nullptr, "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                         53);
    __Vtask_tb_sha256_public__DOT__bus_read__19__data 
        = vlSelfRef.tb_sha256_public__DOT__dut__DOT__tmp_read_data;
    Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                            "@(negedge tb_sha256_public.clk)");
    co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                         nullptr, 
                                                         "@(negedge tb_sha256_public.clk)", 
                                                         "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                         55);
    vlSelfRef.tb_sha256_public__DOT__cs = 0U;
    vlSelfRef.tb_sha256_public__DOT__address = 0U;
    __Vtask_tb_sha256_public__DOT__expect_read__18__actual 
        = __Vtask_tb_sha256_public__DOT__bus_read__19__data;
    if (VL_UNLIKELY(((__Vtask_tb_sha256_public__DOT__expect_read__18__actual 
                      != __Vtask_tb_sha256_public__DOT__expect_read__18__expected)))) {
        VL_SFORMAT_NX(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__20__detail
                      ,"address=%02x expected=%08x observed=%08x",3
                      , '#',8,__Vtask_tb_sha256_public__DOT__expect_read__18__a
                      , '#',32,__Vtask_tb_sha256_public__DOT__expect_read__18__expected
                      , '#',32,__Vtask_tb_sha256_public__DOT__expect_read__18__actual);
        vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__20__code = "register"s;
        VL_WRITEF_NX("SHA_FUNC_FAIL code=%s case=%0d %s\n[%0t] %%Fatal: tb_sha256_public.sv:28: Assertion failed in %m: public-port SHA functional suite failed\n",6, 'M',vlSymsp->name(),"tb_sha256_public.fail", 'T',-9
                     , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__20__code)
                     , '~',32,vlSelfRef.tb_sha256_public__DOT__current_case
                     , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__20__detail)
                     , '#',64,VL_TIME_UNITED_Q(1000));
        VL_STOP_MT("/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 28, "", false);
    }
    __Vtask_tb_sha256_public__DOT__check_reset_registers__17__n = 0U;
    while (VL_GTS_III(32, 0x00000010U, __Vtask_tb_sha256_public__DOT__check_reset_registers__17__n)) {
        __Vtask_tb_sha256_public__DOT__expect_read__21__expected = 0U;
        __Vtask_tb_sha256_public__DOT__expect_read__21__a 
            = (0x000000ffU & ((IData)(0x10U) + __Vtask_tb_sha256_public__DOT__check_reset_registers__17__n));
        __Vtask_tb_sha256_public__DOT__expect_read__21__actual = 0;
        __Vtask_tb_sha256_public__DOT__bus_read__22__a 
            = __Vtask_tb_sha256_public__DOT__expect_read__21__a;
        __Vtask_tb_sha256_public__DOT__bus_read__22__data = 0;
        Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                                "@(negedge tb_sha256_public.clk)");
        co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                             nullptr, 
                                                             "@(negedge tb_sha256_public.clk)", 
                                                             "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                             52);
        vlSelfRef.tb_sha256_public__DOT__cs = 1U;
        vlSelfRef.tb_sha256_public__DOT__we = 0U;
        vlSelfRef.tb_sha256_public__DOT__address = __Vtask_tb_sha256_public__DOT__bus_read__22__a;
        vlSelfRef.tb_sha256_public__DOT__write_data = 0U;
        Vtb_sha256_public___024root____VbeforeTrig_h8ad51a32__0(vlSelf, 
                                                                "@(posedge tb_sha256_public.clk)");
        co_await vlSelfRef.__VtrigSched_h8ad51a32__0.trigger(0U, 
                                                             nullptr, 
                                                             "@(posedge tb_sha256_public.clk)", 
                                                             "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                             53);
        co_await vlSelfRef.__VdlySched.delay(0x00000000000003e8ULL, 
                                             nullptr, 
                                             "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                             53);
        __Vtask_tb_sha256_public__DOT__bus_read__22__data 
            = vlSelfRef.tb_sha256_public__DOT__dut__DOT__tmp_read_data;
        Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                                "@(negedge tb_sha256_public.clk)");
        co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                             nullptr, 
                                                             "@(negedge tb_sha256_public.clk)", 
                                                             "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                             55);
        vlSelfRef.tb_sha256_public__DOT__cs = 0U;
        vlSelfRef.tb_sha256_public__DOT__address = 0U;
        __Vtask_tb_sha256_public__DOT__expect_read__21__actual 
            = __Vtask_tb_sha256_public__DOT__bus_read__22__data;
        if (VL_UNLIKELY(((__Vtask_tb_sha256_public__DOT__expect_read__21__actual 
                          != __Vtask_tb_sha256_public__DOT__expect_read__21__expected)))) {
            VL_SFORMAT_NX(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__23__detail
                          ,"address=%02x expected=%08x observed=%08x",3
                          , '#',8,__Vtask_tb_sha256_public__DOT__expect_read__21__a
                          , '#',32,__Vtask_tb_sha256_public__DOT__expect_read__21__expected
                          , '#',32,__Vtask_tb_sha256_public__DOT__expect_read__21__actual);
            vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__23__code = "register"s;
            VL_WRITEF_NX("SHA_FUNC_FAIL code=%s case=%0d %s\n[%0t] %%Fatal: tb_sha256_public.sv:28: Assertion failed in %m: public-port SHA functional suite failed\n",6, 'M',vlSymsp->name(),"tb_sha256_public.fail", 'T',-9
                         , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__23__code)
                         , '~',32,vlSelfRef.tb_sha256_public__DOT__current_case
                         , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__23__detail)
                         , '#',64,VL_TIME_UNITED_Q(1000));
            VL_STOP_MT("/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 28, "", false);
        }
        __Vtask_tb_sha256_public__DOT__check_reset_registers__17__n 
            = ((IData)(1U) + __Vtask_tb_sha256_public__DOT__check_reset_registers__17__n);
    }
    __Vtask_tb_sha256_public__DOT__check_reset_registers__17__n = 0U;
    while (VL_GTS_III(32, 8U, __Vtask_tb_sha256_public__DOT__check_reset_registers__17__n)) {
        __Vtask_tb_sha256_public__DOT__expect_read__24__expected = 0U;
        __Vtask_tb_sha256_public__DOT__expect_read__24__a 
            = (0x000000ffU & ((IData)(0x20U) + __Vtask_tb_sha256_public__DOT__check_reset_registers__17__n));
        __Vtask_tb_sha256_public__DOT__expect_read__24__actual = 0;
        __Vtask_tb_sha256_public__DOT__bus_read__25__a 
            = __Vtask_tb_sha256_public__DOT__expect_read__24__a;
        __Vtask_tb_sha256_public__DOT__bus_read__25__data = 0;
        Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                                "@(negedge tb_sha256_public.clk)");
        co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                             nullptr, 
                                                             "@(negedge tb_sha256_public.clk)", 
                                                             "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                             52);
        vlSelfRef.tb_sha256_public__DOT__cs = 1U;
        vlSelfRef.tb_sha256_public__DOT__we = 0U;
        vlSelfRef.tb_sha256_public__DOT__address = __Vtask_tb_sha256_public__DOT__bus_read__25__a;
        vlSelfRef.tb_sha256_public__DOT__write_data = 0U;
        Vtb_sha256_public___024root____VbeforeTrig_h8ad51a32__0(vlSelf, 
                                                                "@(posedge tb_sha256_public.clk)");
        co_await vlSelfRef.__VtrigSched_h8ad51a32__0.trigger(0U, 
                                                             nullptr, 
                                                             "@(posedge tb_sha256_public.clk)", 
                                                             "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                             53);
        co_await vlSelfRef.__VdlySched.delay(0x00000000000003e8ULL, 
                                             nullptr, 
                                             "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                             53);
        __Vtask_tb_sha256_public__DOT__bus_read__25__data 
            = vlSelfRef.tb_sha256_public__DOT__dut__DOT__tmp_read_data;
        Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                                "@(negedge tb_sha256_public.clk)");
        co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                             nullptr, 
                                                             "@(negedge tb_sha256_public.clk)", 
                                                             "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                             55);
        vlSelfRef.tb_sha256_public__DOT__cs = 0U;
        vlSelfRef.tb_sha256_public__DOT__address = 0U;
        __Vtask_tb_sha256_public__DOT__expect_read__24__actual 
            = __Vtask_tb_sha256_public__DOT__bus_read__25__data;
        if (VL_UNLIKELY(((__Vtask_tb_sha256_public__DOT__expect_read__24__actual 
                          != __Vtask_tb_sha256_public__DOT__expect_read__24__expected)))) {
            VL_SFORMAT_NX(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__26__detail
                          ,"address=%02x expected=%08x observed=%08x",3
                          , '#',8,__Vtask_tb_sha256_public__DOT__expect_read__24__a
                          , '#',32,__Vtask_tb_sha256_public__DOT__expect_read__24__expected
                          , '#',32,__Vtask_tb_sha256_public__DOT__expect_read__24__actual);
            vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__26__code = "register"s;
            VL_WRITEF_NX("SHA_FUNC_FAIL code=%s case=%0d %s\n[%0t] %%Fatal: tb_sha256_public.sv:28: Assertion failed in %m: public-port SHA functional suite failed\n",6, 'M',vlSymsp->name(),"tb_sha256_public.fail", 'T',-9
                         , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__26__code)
                         , '~',32,vlSelfRef.tb_sha256_public__DOT__current_case
                         , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__26__detail)
                         , '#',64,VL_TIME_UNITED_Q(1000));
            VL_STOP_MT("/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 28, "", false);
        }
        __Vtask_tb_sha256_public__DOT__check_reset_registers__17__n 
            = ((IData)(1U) + __Vtask_tb_sha256_public__DOT__check_reset_registers__17__n);
    }
    __Vtask_tb_sha256_public__DOT__bus_read__27__a = 9U;
    __Vtask_tb_sha256_public__DOT__bus_read__27__data = 0;
    Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                            "@(negedge tb_sha256_public.clk)");
    co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                         nullptr, 
                                                         "@(negedge tb_sha256_public.clk)", 
                                                         "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                         52);
    vlSelfRef.tb_sha256_public__DOT__cs = 1U;
    vlSelfRef.tb_sha256_public__DOT__we = 0U;
    vlSelfRef.tb_sha256_public__DOT__address = __Vtask_tb_sha256_public__DOT__bus_read__27__a;
    vlSelfRef.tb_sha256_public__DOT__write_data = 0U;
    Vtb_sha256_public___024root____VbeforeTrig_h8ad51a32__0(vlSelf, 
                                                            "@(posedge tb_sha256_public.clk)");
    co_await vlSelfRef.__VtrigSched_h8ad51a32__0.trigger(0U, 
                                                         nullptr, 
                                                         "@(posedge tb_sha256_public.clk)", 
                                                         "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                         53);
    co_await vlSelfRef.__VdlySched.delay(0x00000000000003e8ULL, 
                                         nullptr, "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                         53);
    __Vtask_tb_sha256_public__DOT__bus_read__27__data 
        = vlSelfRef.tb_sha256_public__DOT__dut__DOT__tmp_read_data;
    Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                            "@(negedge tb_sha256_public.clk)");
    co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                         nullptr, 
                                                         "@(negedge tb_sha256_public.clk)", 
                                                         "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                         55);
    vlSelfRef.tb_sha256_public__DOT__cs = 0U;
    vlSelfRef.tb_sha256_public__DOT__address = 0U;
    __Vtask_tb_sha256_public__DOT__check_reset_registers__17__status 
        = __Vtask_tb_sha256_public__DOT__bus_read__27__data;
    if (VL_UNLIKELY(((1U != __Vtask_tb_sha256_public__DOT__check_reset_registers__17__status)))) {
        VL_SFORMAT_NX(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__28__detail
                      ,"observed=%08x",1, '#',32,__Vtask_tb_sha256_public__DOT__check_reset_registers__17__status);
        vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__28__code = "reset_status"s;
        VL_WRITEF_NX("SHA_FUNC_FAIL code=%s case=%0d %s\n[%0t] %%Fatal: tb_sha256_public.sv:28: Assertion failed in %m: public-port SHA functional suite failed\n",6, 'M',vlSymsp->name(),"tb_sha256_public.fail", 'T',-9
                     , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__28__code)
                     , '~',32,vlSelfRef.tb_sha256_public__DOT__current_case
                     , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__28__detail)
                     , '#',64,VL_TIME_UNITED_Q(1000));
        VL_STOP_MT("/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 28, "", false);
    }
    vlSelfRef.__Vtask_tb_sha256_public__DOT__protocol__29__name = "reset_registers"s;
    vlSelfRef.tb_sha256_public__DOT__protocol_count 
        = ((IData)(1U) + vlSelfRef.tb_sha256_public__DOT__protocol_count);
    VL_WRITEF_NX("SHA_FUNC_PROTOCOL name=%s\n",1, 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__protocol__29__name));
    Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                            "@(negedge tb_sha256_public.clk)");
    co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                         nullptr, 
                                                         "@(negedge tb_sha256_public.clk)", 
                                                         "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                         142);
    vlSelfRef.tb_sha256_public__DOT__cs = 0U;
    vlSelfRef.tb_sha256_public__DOT__we = 1U;
    vlSelfRef.tb_sha256_public__DOT__address = 0x10U;
    vlSelfRef.tb_sha256_public__DOT__write_data = 0xffffffffU;
    Vtb_sha256_public___024root____VbeforeTrig_h8ad51a32__0(vlSelf, 
                                                            "@(posedge tb_sha256_public.clk)");
    co_await vlSelfRef.__VtrigSched_h8ad51a32__0.trigger(0U, 
                                                         nullptr, 
                                                         "@(posedge tb_sha256_public.clk)", 
                                                         "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                         143);
    co_await vlSelfRef.__VdlySched.delay(0x00000000000003e8ULL, 
                                         nullptr, "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                         143);
    if (VL_UNLIKELY(((0U != vlSelfRef.tb_sha256_public__DOT__dut__DOT__tmp_read_data)))) {
        vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__30__detail = "read_data_not_zero"s;
        vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__30__code = "inactive_cs"s;
        VL_WRITEF_NX("SHA_FUNC_FAIL code=%s case=%0d %s\n[%0t] %%Fatal: tb_sha256_public.sv:28: Assertion failed in %m: public-port SHA functional suite failed\n",6, 'M',vlSymsp->name(),"tb_sha256_public.fail", 'T',-9
                     , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__30__code)
                     , '~',32,vlSelfRef.tb_sha256_public__DOT__current_case
                     , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__30__detail)
                     , '#',64,VL_TIME_UNITED_Q(1000));
        VL_STOP_MT("/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 28, "", false);
    }
    Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                            "@(negedge tb_sha256_public.clk)");
    co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                         nullptr, 
                                                         "@(negedge tb_sha256_public.clk)", 
                                                         "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                         144);
    vlSelfRef.tb_sha256_public__DOT__address = 8U;
    vlSelfRef.tb_sha256_public__DOT__write_data = 7U;
    Vtb_sha256_public___024root____VbeforeTrig_h8ad51a32__0(vlSelf, 
                                                            "@(posedge tb_sha256_public.clk)");
    co_await vlSelfRef.__VtrigSched_h8ad51a32__0.trigger(0U, 
                                                         nullptr, 
                                                         "@(posedge tb_sha256_public.clk)", 
                                                         "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                         145);
    co_await vlSelfRef.__VdlySched.delay(0x00000000000003e8ULL, 
                                         nullptr, "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                         145);
    if (VL_UNLIKELY(((0U != vlSelfRef.tb_sha256_public__DOT__dut__DOT__tmp_read_data)))) {
        vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__31__detail = "control_read_not_zero"s;
        vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__31__code = "inactive_cs"s;
        VL_WRITEF_NX("SHA_FUNC_FAIL code=%s case=%0d %s\n[%0t] %%Fatal: tb_sha256_public.sv:28: Assertion failed in %m: public-port SHA functional suite failed\n",6, 'M',vlSymsp->name(),"tb_sha256_public.fail", 'T',-9
                     , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__31__code)
                     , '~',32,vlSelfRef.tb_sha256_public__DOT__current_case
                     , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__31__detail)
                     , '#',64,VL_TIME_UNITED_Q(1000));
        VL_STOP_MT("/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 28, "", false);
    }
    Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                            "@(negedge tb_sha256_public.clk)");
    co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                         nullptr, 
                                                         "@(negedge tb_sha256_public.clk)", 
                                                         "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                         146);
    vlSelfRef.tb_sha256_public__DOT__cs = 0U;
    vlSelfRef.tb_sha256_public__DOT__we = 0U;
    vlSelfRef.tb_sha256_public__DOT__address = 0U;
    vlSelfRef.tb_sha256_public__DOT__write_data = 0U;
    co_await vlSelfRef.__VdlySched.delay(0x00000000000003e8ULL, 
                                         nullptr, "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                         147);
    __Vtask_tb_sha256_public__DOT__expect_read__33__expected = 0U;
    __Vtask_tb_sha256_public__DOT__expect_read__33__a = 0x10U;
    __Vtask_tb_sha256_public__DOT__expect_read__33__actual = 0;
    __Vtask_tb_sha256_public__DOT__bus_read__34__a 
        = __Vtask_tb_sha256_public__DOT__expect_read__33__a;
    __Vtask_tb_sha256_public__DOT__bus_read__34__data = 0;
    if (VL_UNLIKELY(((0U != vlSelfRef.tb_sha256_public__DOT__dut__DOT__tmp_read_data)))) {
        vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__32__detail = "name_read_not_zero"s;
        vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__32__code = "inactive_cs"s;
        VL_WRITEF_NX("SHA_FUNC_FAIL code=%s case=%0d %s\n[%0t] %%Fatal: tb_sha256_public.sv:28: Assertion failed in %m: public-port SHA functional suite failed\n",6, 'M',vlSymsp->name(),"tb_sha256_public.fail", 'T',-9
                     , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__32__code)
                     , '~',32,vlSelfRef.tb_sha256_public__DOT__current_case
                     , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__32__detail)
                     , '#',64,VL_TIME_UNITED_Q(1000));
        VL_STOP_MT("/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 28, "", false);
    }
    Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                            "@(negedge tb_sha256_public.clk)");
    co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                         nullptr, 
                                                         "@(negedge tb_sha256_public.clk)", 
                                                         "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                         52);
    vlSelfRef.tb_sha256_public__DOT__cs = 1U;
    vlSelfRef.tb_sha256_public__DOT__we = 0U;
    vlSelfRef.tb_sha256_public__DOT__address = __Vtask_tb_sha256_public__DOT__bus_read__34__a;
    vlSelfRef.tb_sha256_public__DOT__write_data = 0U;
    Vtb_sha256_public___024root____VbeforeTrig_h8ad51a32__0(vlSelf, 
                                                            "@(posedge tb_sha256_public.clk)");
    co_await vlSelfRef.__VtrigSched_h8ad51a32__0.trigger(0U, 
                                                         nullptr, 
                                                         "@(posedge tb_sha256_public.clk)", 
                                                         "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                         53);
    co_await vlSelfRef.__VdlySched.delay(0x00000000000003e8ULL, 
                                         nullptr, "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                         53);
    __Vtask_tb_sha256_public__DOT__bus_read__34__data 
        = vlSelfRef.tb_sha256_public__DOT__dut__DOT__tmp_read_data;
    Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                            "@(negedge tb_sha256_public.clk)");
    co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                         nullptr, 
                                                         "@(negedge tb_sha256_public.clk)", 
                                                         "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                         55);
    vlSelfRef.tb_sha256_public__DOT__cs = 0U;
    vlSelfRef.tb_sha256_public__DOT__address = 0U;
    __Vtask_tb_sha256_public__DOT__expect_read__33__actual 
        = __Vtask_tb_sha256_public__DOT__bus_read__34__data;
    if (VL_UNLIKELY(((__Vtask_tb_sha256_public__DOT__expect_read__33__actual 
                      != __Vtask_tb_sha256_public__DOT__expect_read__33__expected)))) {
        VL_SFORMAT_NX(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__35__detail
                      ,"address=%02x expected=%08x observed=%08x",3
                      , '#',8,__Vtask_tb_sha256_public__DOT__expect_read__33__a
                      , '#',32,__Vtask_tb_sha256_public__DOT__expect_read__33__expected
                      , '#',32,__Vtask_tb_sha256_public__DOT__expect_read__33__actual);
        vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__35__code = "register"s;
        VL_WRITEF_NX("SHA_FUNC_FAIL code=%s case=%0d %s\n[%0t] %%Fatal: tb_sha256_public.sv:28: Assertion failed in %m: public-port SHA functional suite failed\n",6, 'M',vlSymsp->name(),"tb_sha256_public.fail", 'T',-9
                     , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__35__code)
                     , '~',32,vlSelfRef.tb_sha256_public__DOT__current_case
                     , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__35__detail)
                     , '#',64,VL_TIME_UNITED_Q(1000));
        VL_STOP_MT("/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 28, "", false);
    }
    __Vtask_tb_sha256_public__DOT__expect_read__36__expected = 4U;
    __Vtask_tb_sha256_public__DOT__expect_read__36__a = 8U;
    __Vtask_tb_sha256_public__DOT__expect_read__36__actual = 0;
    __Vtask_tb_sha256_public__DOT__bus_read__37__a 
        = __Vtask_tb_sha256_public__DOT__expect_read__36__a;
    __Vtask_tb_sha256_public__DOT__bus_read__37__data = 0;
    Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                            "@(negedge tb_sha256_public.clk)");
    co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                         nullptr, 
                                                         "@(negedge tb_sha256_public.clk)", 
                                                         "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                         52);
    vlSelfRef.tb_sha256_public__DOT__cs = 1U;
    vlSelfRef.tb_sha256_public__DOT__we = 0U;
    vlSelfRef.tb_sha256_public__DOT__address = __Vtask_tb_sha256_public__DOT__bus_read__37__a;
    vlSelfRef.tb_sha256_public__DOT__write_data = 0U;
    Vtb_sha256_public___024root____VbeforeTrig_h8ad51a32__0(vlSelf, 
                                                            "@(posedge tb_sha256_public.clk)");
    co_await vlSelfRef.__VtrigSched_h8ad51a32__0.trigger(0U, 
                                                         nullptr, 
                                                         "@(posedge tb_sha256_public.clk)", 
                                                         "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                         53);
    co_await vlSelfRef.__VdlySched.delay(0x00000000000003e8ULL, 
                                         nullptr, "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                         53);
    __Vtask_tb_sha256_public__DOT__bus_read__37__data 
        = vlSelfRef.tb_sha256_public__DOT__dut__DOT__tmp_read_data;
    Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                            "@(negedge tb_sha256_public.clk)");
    co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                         nullptr, 
                                                         "@(negedge tb_sha256_public.clk)", 
                                                         "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                         55);
    vlSelfRef.tb_sha256_public__DOT__cs = 0U;
    vlSelfRef.tb_sha256_public__DOT__address = 0U;
    __Vtask_tb_sha256_public__DOT__expect_read__36__actual 
        = __Vtask_tb_sha256_public__DOT__bus_read__37__data;
    if (VL_UNLIKELY(((__Vtask_tb_sha256_public__DOT__expect_read__36__actual 
                      != __Vtask_tb_sha256_public__DOT__expect_read__36__expected)))) {
        VL_SFORMAT_NX(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__38__detail
                      ,"address=%02x expected=%08x observed=%08x",3
                      , '#',8,__Vtask_tb_sha256_public__DOT__expect_read__36__a
                      , '#',32,__Vtask_tb_sha256_public__DOT__expect_read__36__expected
                      , '#',32,__Vtask_tb_sha256_public__DOT__expect_read__36__actual);
        vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__38__code = "register"s;
        VL_WRITEF_NX("SHA_FUNC_FAIL code=%s case=%0d %s\n[%0t] %%Fatal: tb_sha256_public.sv:28: Assertion failed in %m: public-port SHA functional suite failed\n",6, 'M',vlSymsp->name(),"tb_sha256_public.fail", 'T',-9
                     , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__38__code)
                     , '~',32,vlSelfRef.tb_sha256_public__DOT__current_case
                     , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__38__detail)
                     , '#',64,VL_TIME_UNITED_Q(1000));
        VL_STOP_MT("/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 28, "", false);
    }
    vlSelfRef.__Vtask_tb_sha256_public__DOT__protocol__39__name = "inactive_cs"s;
    vlSelfRef.tb_sha256_public__DOT__protocol_count 
        = ((IData)(1U) + vlSelfRef.tb_sha256_public__DOT__protocol_count);
    VL_WRITEF_NX("SHA_FUNC_PROTOCOL name=%s\n",1, 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__protocol__39__name));
    __Vtask_tb_sha256_public__DOT__expect_read__40__expected = 0U;
    __Vtask_tb_sha256_public__DOT__expect_read__40__a = 3U;
    __Vtask_tb_sha256_public__DOT__expect_read__40__actual = 0;
    __Vtask_tb_sha256_public__DOT__bus_read__41__a 
        = __Vtask_tb_sha256_public__DOT__expect_read__40__a;
    __Vtask_tb_sha256_public__DOT__bus_read__41__data = 0;
    Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                            "@(negedge tb_sha256_public.clk)");
    co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                         nullptr, 
                                                         "@(negedge tb_sha256_public.clk)", 
                                                         "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                         52);
    vlSelfRef.tb_sha256_public__DOT__cs = 1U;
    vlSelfRef.tb_sha256_public__DOT__we = 0U;
    vlSelfRef.tb_sha256_public__DOT__address = __Vtask_tb_sha256_public__DOT__bus_read__41__a;
    vlSelfRef.tb_sha256_public__DOT__write_data = 0U;
    Vtb_sha256_public___024root____VbeforeTrig_h8ad51a32__0(vlSelf, 
                                                            "@(posedge tb_sha256_public.clk)");
    co_await vlSelfRef.__VtrigSched_h8ad51a32__0.trigger(0U, 
                                                         nullptr, 
                                                         "@(posedge tb_sha256_public.clk)", 
                                                         "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                         53);
    co_await vlSelfRef.__VdlySched.delay(0x00000000000003e8ULL, 
                                         nullptr, "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                         53);
    __Vtask_tb_sha256_public__DOT__bus_read__41__data 
        = vlSelfRef.tb_sha256_public__DOT__dut__DOT__tmp_read_data;
    Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                            "@(negedge tb_sha256_public.clk)");
    co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                         nullptr, 
                                                         "@(negedge tb_sha256_public.clk)", 
                                                         "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                         55);
    vlSelfRef.tb_sha256_public__DOT__cs = 0U;
    vlSelfRef.tb_sha256_public__DOT__address = 0U;
    __Vtask_tb_sha256_public__DOT__expect_read__40__actual 
        = __Vtask_tb_sha256_public__DOT__bus_read__41__data;
    if (VL_UNLIKELY(((__Vtask_tb_sha256_public__DOT__expect_read__40__actual 
                      != __Vtask_tb_sha256_public__DOT__expect_read__40__expected)))) {
        VL_SFORMAT_NX(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__42__detail
                      ,"address=%02x expected=%08x observed=%08x",3
                      , '#',8,__Vtask_tb_sha256_public__DOT__expect_read__40__a
                      , '#',32,__Vtask_tb_sha256_public__DOT__expect_read__40__expected
                      , '#',32,__Vtask_tb_sha256_public__DOT__expect_read__40__actual);
        vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__42__code = "register"s;
        VL_WRITEF_NX("SHA_FUNC_FAIL code=%s case=%0d %s\n[%0t] %%Fatal: tb_sha256_public.sv:28: Assertion failed in %m: public-port SHA functional suite failed\n",6, 'M',vlSymsp->name(),"tb_sha256_public.fail", 'T',-9
                     , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__42__code)
                     , '~',32,vlSelfRef.tb_sha256_public__DOT__current_case
                     , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__42__detail)
                     , '#',64,VL_TIME_UNITED_Q(1000));
        VL_STOP_MT("/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 28, "", false);
    }
    __Vtask_tb_sha256_public__DOT__expect_read__43__expected = 0U;
    __Vtask_tb_sha256_public__DOT__expect_read__43__a = 0x0aU;
    __Vtask_tb_sha256_public__DOT__expect_read__43__actual = 0;
    __Vtask_tb_sha256_public__DOT__bus_read__44__a 
        = __Vtask_tb_sha256_public__DOT__expect_read__43__a;
    __Vtask_tb_sha256_public__DOT__bus_read__44__data = 0;
    Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                            "@(negedge tb_sha256_public.clk)");
    co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                         nullptr, 
                                                         "@(negedge tb_sha256_public.clk)", 
                                                         "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                         52);
    vlSelfRef.tb_sha256_public__DOT__cs = 1U;
    vlSelfRef.tb_sha256_public__DOT__we = 0U;
    vlSelfRef.tb_sha256_public__DOT__address = __Vtask_tb_sha256_public__DOT__bus_read__44__a;
    vlSelfRef.tb_sha256_public__DOT__write_data = 0U;
    Vtb_sha256_public___024root____VbeforeTrig_h8ad51a32__0(vlSelf, 
                                                            "@(posedge tb_sha256_public.clk)");
    co_await vlSelfRef.__VtrigSched_h8ad51a32__0.trigger(0U, 
                                                         nullptr, 
                                                         "@(posedge tb_sha256_public.clk)", 
                                                         "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                         53);
    co_await vlSelfRef.__VdlySched.delay(0x00000000000003e8ULL, 
                                         nullptr, "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                         53);
    __Vtask_tb_sha256_public__DOT__bus_read__44__data 
        = vlSelfRef.tb_sha256_public__DOT__dut__DOT__tmp_read_data;
    Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                            "@(negedge tb_sha256_public.clk)");
    co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                         nullptr, 
                                                         "@(negedge tb_sha256_public.clk)", 
                                                         "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                         55);
    vlSelfRef.tb_sha256_public__DOT__cs = 0U;
    vlSelfRef.tb_sha256_public__DOT__address = 0U;
    __Vtask_tb_sha256_public__DOT__expect_read__43__actual 
        = __Vtask_tb_sha256_public__DOT__bus_read__44__data;
    if (VL_UNLIKELY(((__Vtask_tb_sha256_public__DOT__expect_read__43__actual 
                      != __Vtask_tb_sha256_public__DOT__expect_read__43__expected)))) {
        VL_SFORMAT_NX(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__45__detail
                      ,"address=%02x expected=%08x observed=%08x",3
                      , '#',8,__Vtask_tb_sha256_public__DOT__expect_read__43__a
                      , '#',32,__Vtask_tb_sha256_public__DOT__expect_read__43__expected
                      , '#',32,__Vtask_tb_sha256_public__DOT__expect_read__43__actual);
        vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__45__code = "register"s;
        VL_WRITEF_NX("SHA_FUNC_FAIL code=%s case=%0d %s\n[%0t] %%Fatal: tb_sha256_public.sv:28: Assertion failed in %m: public-port SHA functional suite failed\n",6, 'M',vlSymsp->name(),"tb_sha256_public.fail", 'T',-9
                     , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__45__code)
                     , '~',32,vlSelfRef.tb_sha256_public__DOT__current_case
                     , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__45__detail)
                     , '#',64,VL_TIME_UNITED_Q(1000));
        VL_STOP_MT("/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 28, "", false);
    }
    __Vtask_tb_sha256_public__DOT__expect_read__46__expected = 0U;
    __Vtask_tb_sha256_public__DOT__expect_read__46__a = 0x2fU;
    __Vtask_tb_sha256_public__DOT__expect_read__46__actual = 0;
    __Vtask_tb_sha256_public__DOT__bus_read__47__a 
        = __Vtask_tb_sha256_public__DOT__expect_read__46__a;
    __Vtask_tb_sha256_public__DOT__bus_read__47__data = 0;
    Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                            "@(negedge tb_sha256_public.clk)");
    co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                         nullptr, 
                                                         "@(negedge tb_sha256_public.clk)", 
                                                         "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                         52);
    vlSelfRef.tb_sha256_public__DOT__cs = 1U;
    vlSelfRef.tb_sha256_public__DOT__we = 0U;
    vlSelfRef.tb_sha256_public__DOT__address = __Vtask_tb_sha256_public__DOT__bus_read__47__a;
    vlSelfRef.tb_sha256_public__DOT__write_data = 0U;
    Vtb_sha256_public___024root____VbeforeTrig_h8ad51a32__0(vlSelf, 
                                                            "@(posedge tb_sha256_public.clk)");
    co_await vlSelfRef.__VtrigSched_h8ad51a32__0.trigger(0U, 
                                                         nullptr, 
                                                         "@(posedge tb_sha256_public.clk)", 
                                                         "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                         53);
    co_await vlSelfRef.__VdlySched.delay(0x00000000000003e8ULL, 
                                         nullptr, "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                         53);
    __Vtask_tb_sha256_public__DOT__bus_read__47__data 
        = vlSelfRef.tb_sha256_public__DOT__dut__DOT__tmp_read_data;
    Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                            "@(negedge tb_sha256_public.clk)");
    co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                         nullptr, 
                                                         "@(negedge tb_sha256_public.clk)", 
                                                         "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                         55);
    vlSelfRef.tb_sha256_public__DOT__cs = 0U;
    vlSelfRef.tb_sha256_public__DOT__address = 0U;
    __Vtask_tb_sha256_public__DOT__expect_read__46__actual 
        = __Vtask_tb_sha256_public__DOT__bus_read__47__data;
    if (VL_UNLIKELY(((__Vtask_tb_sha256_public__DOT__expect_read__46__actual 
                      != __Vtask_tb_sha256_public__DOT__expect_read__46__expected)))) {
        VL_SFORMAT_NX(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__48__detail
                      ,"address=%02x expected=%08x observed=%08x",3
                      , '#',8,__Vtask_tb_sha256_public__DOT__expect_read__46__a
                      , '#',32,__Vtask_tb_sha256_public__DOT__expect_read__46__expected
                      , '#',32,__Vtask_tb_sha256_public__DOT__expect_read__46__actual);
        vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__48__code = "register"s;
        VL_WRITEF_NX("SHA_FUNC_FAIL code=%s case=%0d %s\n[%0t] %%Fatal: tb_sha256_public.sv:28: Assertion failed in %m: public-port SHA functional suite failed\n",6, 'M',vlSymsp->name(),"tb_sha256_public.fail", 'T',-9
                     , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__48__code)
                     , '~',32,vlSelfRef.tb_sha256_public__DOT__current_case
                     , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__48__detail)
                     , '#',64,VL_TIME_UNITED_Q(1000));
        VL_STOP_MT("/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 28, "", false);
    }
    __Vtask_tb_sha256_public__DOT__expect_read__49__expected = 0U;
    __Vtask_tb_sha256_public__DOT__expect_read__49__a = 0xffU;
    __Vtask_tb_sha256_public__DOT__expect_read__49__actual = 0;
    __Vtask_tb_sha256_public__DOT__bus_read__50__a 
        = __Vtask_tb_sha256_public__DOT__expect_read__49__a;
    __Vtask_tb_sha256_public__DOT__bus_read__50__data = 0;
    Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                            "@(negedge tb_sha256_public.clk)");
    co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                         nullptr, 
                                                         "@(negedge tb_sha256_public.clk)", 
                                                         "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                         52);
    vlSelfRef.tb_sha256_public__DOT__cs = 1U;
    vlSelfRef.tb_sha256_public__DOT__we = 0U;
    vlSelfRef.tb_sha256_public__DOT__address = __Vtask_tb_sha256_public__DOT__bus_read__50__a;
    vlSelfRef.tb_sha256_public__DOT__write_data = 0U;
    Vtb_sha256_public___024root____VbeforeTrig_h8ad51a32__0(vlSelf, 
                                                            "@(posedge tb_sha256_public.clk)");
    co_await vlSelfRef.__VtrigSched_h8ad51a32__0.trigger(0U, 
                                                         nullptr, 
                                                         "@(posedge tb_sha256_public.clk)", 
                                                         "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                         53);
    co_await vlSelfRef.__VdlySched.delay(0x00000000000003e8ULL, 
                                         nullptr, "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                         53);
    __Vtask_tb_sha256_public__DOT__bus_read__50__data 
        = vlSelfRef.tb_sha256_public__DOT__dut__DOT__tmp_read_data;
    Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                            "@(negedge tb_sha256_public.clk)");
    co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                         nullptr, 
                                                         "@(negedge tb_sha256_public.clk)", 
                                                         "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                         55);
    vlSelfRef.tb_sha256_public__DOT__cs = 0U;
    vlSelfRef.tb_sha256_public__DOT__address = 0U;
    __Vtask_tb_sha256_public__DOT__expect_read__49__actual 
        = __Vtask_tb_sha256_public__DOT__bus_read__50__data;
    if (VL_UNLIKELY(((__Vtask_tb_sha256_public__DOT__expect_read__49__actual 
                      != __Vtask_tb_sha256_public__DOT__expect_read__49__expected)))) {
        VL_SFORMAT_NX(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__51__detail
                      ,"address=%02x expected=%08x observed=%08x",3
                      , '#',8,__Vtask_tb_sha256_public__DOT__expect_read__49__a
                      , '#',32,__Vtask_tb_sha256_public__DOT__expect_read__49__expected
                      , '#',32,__Vtask_tb_sha256_public__DOT__expect_read__49__actual);
        vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__51__code = "register"s;
        VL_WRITEF_NX("SHA_FUNC_FAIL code=%s case=%0d %s\n[%0t] %%Fatal: tb_sha256_public.sv:28: Assertion failed in %m: public-port SHA functional suite failed\n",6, 'M',vlSymsp->name(),"tb_sha256_public.fail", 'T',-9
                     , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__51__code)
                     , '~',32,vlSelfRef.tb_sha256_public__DOT__current_case
                     , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__51__detail)
                     , '#',64,VL_TIME_UNITED_Q(1000));
        VL_STOP_MT("/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 28, "", false);
    }
    __Vtask_tb_sha256_public__DOT__bus_write__52__data = 0xffffffffU;
    __Vtask_tb_sha256_public__DOT__bus_write__52__a = 3U;
    Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                            "@(negedge tb_sha256_public.clk)");
    co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                         nullptr, 
                                                         "@(negedge tb_sha256_public.clk)", 
                                                         "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                         44);
    vlSelfRef.tb_sha256_public__DOT__cs = 1U;
    vlSelfRef.tb_sha256_public__DOT__we = 1U;
    vlSelfRef.tb_sha256_public__DOT__address = __Vtask_tb_sha256_public__DOT__bus_write__52__a;
    vlSelfRef.tb_sha256_public__DOT__write_data = __Vtask_tb_sha256_public__DOT__bus_write__52__data;
    Vtb_sha256_public___024root____VbeforeTrig_h8ad51a32__0(vlSelf, 
                                                            "@(posedge tb_sha256_public.clk)");
    co_await vlSelfRef.__VtrigSched_h8ad51a32__0.trigger(0U, 
                                                         nullptr, 
                                                         "@(posedge tb_sha256_public.clk)", 
                                                         "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                         45);
    co_await vlSelfRef.__VdlySched.delay(0x00000000000003e8ULL, 
                                         nullptr, "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                         45);
    if (VL_UNLIKELY(((0U != vlSelfRef.tb_sha256_public__DOT__dut__DOT__tmp_read_data)))) {
        vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__53__detail = "source_default_must_be_zero"s;
        vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__53__code = "write_read_data"s;
        VL_WRITEF_NX("SHA_FUNC_FAIL code=%s case=%0d %s\n[%0t] %%Fatal: tb_sha256_public.sv:28: Assertion failed in %m: public-port SHA functional suite failed\n",6, 'M',vlSymsp->name(),"tb_sha256_public.fail", 'T',-9
                     , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__53__code)
                     , '~',32,vlSelfRef.tb_sha256_public__DOT__current_case
                     , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__53__detail)
                     , '#',64,VL_TIME_UNITED_Q(1000));
        VL_STOP_MT("/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 28, "", false);
    }
    Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                            "@(negedge tb_sha256_public.clk)");
    co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                         nullptr, 
                                                         "@(negedge tb_sha256_public.clk)", 
                                                         "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                         47);
    vlSelfRef.tb_sha256_public__DOT__cs = 0U;
    vlSelfRef.tb_sha256_public__DOT__we = 0U;
    vlSelfRef.tb_sha256_public__DOT__address = 0U;
    vlSelfRef.tb_sha256_public__DOT__write_data = 0U;
    __Vtask_tb_sha256_public__DOT__bus_write__54__data = 0xffffffffU;
    __Vtask_tb_sha256_public__DOT__bus_write__54__a = 0xffU;
    Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                            "@(negedge tb_sha256_public.clk)");
    co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                         nullptr, 
                                                         "@(negedge tb_sha256_public.clk)", 
                                                         "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                         44);
    vlSelfRef.tb_sha256_public__DOT__cs = 1U;
    vlSelfRef.tb_sha256_public__DOT__we = 1U;
    vlSelfRef.tb_sha256_public__DOT__address = __Vtask_tb_sha256_public__DOT__bus_write__54__a;
    vlSelfRef.tb_sha256_public__DOT__write_data = __Vtask_tb_sha256_public__DOT__bus_write__54__data;
    Vtb_sha256_public___024root____VbeforeTrig_h8ad51a32__0(vlSelf, 
                                                            "@(posedge tb_sha256_public.clk)");
    co_await vlSelfRef.__VtrigSched_h8ad51a32__0.trigger(0U, 
                                                         nullptr, 
                                                         "@(posedge tb_sha256_public.clk)", 
                                                         "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                         45);
    co_await vlSelfRef.__VdlySched.delay(0x00000000000003e8ULL, 
                                         nullptr, "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                         45);
    if (VL_UNLIKELY(((0U != vlSelfRef.tb_sha256_public__DOT__dut__DOT__tmp_read_data)))) {
        vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__55__detail = "source_default_must_be_zero"s;
        vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__55__code = "write_read_data"s;
        VL_WRITEF_NX("SHA_FUNC_FAIL code=%s case=%0d %s\n[%0t] %%Fatal: tb_sha256_public.sv:28: Assertion failed in %m: public-port SHA functional suite failed\n",6, 'M',vlSymsp->name(),"tb_sha256_public.fail", 'T',-9
                     , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__55__code)
                     , '~',32,vlSelfRef.tb_sha256_public__DOT__current_case
                     , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__55__detail)
                     , '#',64,VL_TIME_UNITED_Q(1000));
        VL_STOP_MT("/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 28, "", false);
    }
    Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                            "@(negedge tb_sha256_public.clk)");
    co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                         nullptr, 
                                                         "@(negedge tb_sha256_public.clk)", 
                                                         "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                         47);
    vlSelfRef.tb_sha256_public__DOT__cs = 0U;
    vlSelfRef.tb_sha256_public__DOT__we = 0U;
    vlSelfRef.tb_sha256_public__DOT__address = 0U;
    vlSelfRef.tb_sha256_public__DOT__write_data = 0U;
    __Vtask_tb_sha256_public__DOT__expect_read__56__expected = 0x73686132U;
    __Vtask_tb_sha256_public__DOT__expect_read__56__a = 0U;
    __Vtask_tb_sha256_public__DOT__expect_read__56__actual = 0;
    __Vtask_tb_sha256_public__DOT__bus_read__57__a 
        = __Vtask_tb_sha256_public__DOT__expect_read__56__a;
    __Vtask_tb_sha256_public__DOT__bus_read__57__data = 0;
    Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                            "@(negedge tb_sha256_public.clk)");
    co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                         nullptr, 
                                                         "@(negedge tb_sha256_public.clk)", 
                                                         "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                         52);
    vlSelfRef.tb_sha256_public__DOT__cs = 1U;
    vlSelfRef.tb_sha256_public__DOT__we = 0U;
    vlSelfRef.tb_sha256_public__DOT__address = __Vtask_tb_sha256_public__DOT__bus_read__57__a;
    vlSelfRef.tb_sha256_public__DOT__write_data = 0U;
    Vtb_sha256_public___024root____VbeforeTrig_h8ad51a32__0(vlSelf, 
                                                            "@(posedge tb_sha256_public.clk)");
    co_await vlSelfRef.__VtrigSched_h8ad51a32__0.trigger(0U, 
                                                         nullptr, 
                                                         "@(posedge tb_sha256_public.clk)", 
                                                         "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                         53);
    co_await vlSelfRef.__VdlySched.delay(0x00000000000003e8ULL, 
                                         nullptr, "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                         53);
    __Vtask_tb_sha256_public__DOT__bus_read__57__data 
        = vlSelfRef.tb_sha256_public__DOT__dut__DOT__tmp_read_data;
    Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                            "@(negedge tb_sha256_public.clk)");
    co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                         nullptr, 
                                                         "@(negedge tb_sha256_public.clk)", 
                                                         "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                         55);
    vlSelfRef.tb_sha256_public__DOT__cs = 0U;
    vlSelfRef.tb_sha256_public__DOT__address = 0U;
    __Vtask_tb_sha256_public__DOT__expect_read__56__actual 
        = __Vtask_tb_sha256_public__DOT__bus_read__57__data;
    if (VL_UNLIKELY(((__Vtask_tb_sha256_public__DOT__expect_read__56__actual 
                      != __Vtask_tb_sha256_public__DOT__expect_read__56__expected)))) {
        VL_SFORMAT_NX(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__58__detail
                      ,"address=%02x expected=%08x observed=%08x",3
                      , '#',8,__Vtask_tb_sha256_public__DOT__expect_read__56__a
                      , '#',32,__Vtask_tb_sha256_public__DOT__expect_read__56__expected
                      , '#',32,__Vtask_tb_sha256_public__DOT__expect_read__56__actual);
        vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__58__code = "register"s;
        VL_WRITEF_NX("SHA_FUNC_FAIL code=%s case=%0d %s\n[%0t] %%Fatal: tb_sha256_public.sv:28: Assertion failed in %m: public-port SHA functional suite failed\n",6, 'M',vlSymsp->name(),"tb_sha256_public.fail", 'T',-9
                     , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__58__code)
                     , '~',32,vlSelfRef.tb_sha256_public__DOT__current_case
                     , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__58__detail)
                     , '#',64,VL_TIME_UNITED_Q(1000));
        VL_STOP_MT("/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 28, "", false);
    }
    __Vtask_tb_sha256_public__DOT__expect_read__59__expected = 4U;
    __Vtask_tb_sha256_public__DOT__expect_read__59__a = 8U;
    __Vtask_tb_sha256_public__DOT__expect_read__59__actual = 0;
    __Vtask_tb_sha256_public__DOT__bus_read__60__a 
        = __Vtask_tb_sha256_public__DOT__expect_read__59__a;
    __Vtask_tb_sha256_public__DOT__bus_read__60__data = 0;
    Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                            "@(negedge tb_sha256_public.clk)");
    co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                         nullptr, 
                                                         "@(negedge tb_sha256_public.clk)", 
                                                         "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                         52);
    vlSelfRef.tb_sha256_public__DOT__cs = 1U;
    vlSelfRef.tb_sha256_public__DOT__we = 0U;
    vlSelfRef.tb_sha256_public__DOT__address = __Vtask_tb_sha256_public__DOT__bus_read__60__a;
    vlSelfRef.tb_sha256_public__DOT__write_data = 0U;
    Vtb_sha256_public___024root____VbeforeTrig_h8ad51a32__0(vlSelf, 
                                                            "@(posedge tb_sha256_public.clk)");
    co_await vlSelfRef.__VtrigSched_h8ad51a32__0.trigger(0U, 
                                                         nullptr, 
                                                         "@(posedge tb_sha256_public.clk)", 
                                                         "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                         53);
    co_await vlSelfRef.__VdlySched.delay(0x00000000000003e8ULL, 
                                         nullptr, "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                         53);
    __Vtask_tb_sha256_public__DOT__bus_read__60__data 
        = vlSelfRef.tb_sha256_public__DOT__dut__DOT__tmp_read_data;
    Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                            "@(negedge tb_sha256_public.clk)");
    co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                         nullptr, 
                                                         "@(negedge tb_sha256_public.clk)", 
                                                         "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                         55);
    vlSelfRef.tb_sha256_public__DOT__cs = 0U;
    vlSelfRef.tb_sha256_public__DOT__address = 0U;
    __Vtask_tb_sha256_public__DOT__expect_read__59__actual 
        = __Vtask_tb_sha256_public__DOT__bus_read__60__data;
    if (VL_UNLIKELY(((__Vtask_tb_sha256_public__DOT__expect_read__59__actual 
                      != __Vtask_tb_sha256_public__DOT__expect_read__59__expected)))) {
        VL_SFORMAT_NX(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__61__detail
                      ,"address=%02x expected=%08x observed=%08x",3
                      , '#',8,__Vtask_tb_sha256_public__DOT__expect_read__59__a
                      , '#',32,__Vtask_tb_sha256_public__DOT__expect_read__59__expected
                      , '#',32,__Vtask_tb_sha256_public__DOT__expect_read__59__actual);
        vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__61__code = "register"s;
        VL_WRITEF_NX("SHA_FUNC_FAIL code=%s case=%0d %s\n[%0t] %%Fatal: tb_sha256_public.sv:28: Assertion failed in %m: public-port SHA functional suite failed\n",6, 'M',vlSymsp->name(),"tb_sha256_public.fail", 'T',-9
                     , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__61__code)
                     , '~',32,vlSelfRef.tb_sha256_public__DOT__current_case
                     , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__61__detail)
                     , '#',64,VL_TIME_UNITED_Q(1000));
        VL_STOP_MT("/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 28, "", false);
    }
    vlSelfRef.__Vtask_tb_sha256_public__DOT__protocol__62__name = "unsupported"s;
    vlSelfRef.tb_sha256_public__DOT__protocol_count 
        = ((IData)(1U) + vlSelfRef.tb_sha256_public__DOT__protocol_count);
    VL_WRITEF_NX("SHA_FUNC_PROTOCOL name=%s\n",1, 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__protocol__62__name));
    __Vtask_tb_sha256_public__DOT__basic_protocol__6__n = 0U;
    while (VL_GTS_III(32, 0x00000010U, __Vtask_tb_sha256_public__DOT__basic_protocol__6__n)) {
        __Vtask_tb_sha256_public__DOT__bus_write__63__data 
            = ((IData)(0x5a5a0000U) + __Vtask_tb_sha256_public__DOT__basic_protocol__6__n);
        __Vtask_tb_sha256_public__DOT__bus_write__63__a 
            = (0x000000ffU & ((IData)(0x10U) + __Vtask_tb_sha256_public__DOT__basic_protocol__6__n));
        Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                                "@(negedge tb_sha256_public.clk)");
        co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                             nullptr, 
                                                             "@(negedge tb_sha256_public.clk)", 
                                                             "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                             44);
        vlSelfRef.tb_sha256_public__DOT__cs = 1U;
        vlSelfRef.tb_sha256_public__DOT__we = 1U;
        vlSelfRef.tb_sha256_public__DOT__address = __Vtask_tb_sha256_public__DOT__bus_write__63__a;
        vlSelfRef.tb_sha256_public__DOT__write_data 
            = __Vtask_tb_sha256_public__DOT__bus_write__63__data;
        Vtb_sha256_public___024root____VbeforeTrig_h8ad51a32__0(vlSelf, 
                                                                "@(posedge tb_sha256_public.clk)");
        co_await vlSelfRef.__VtrigSched_h8ad51a32__0.trigger(0U, 
                                                             nullptr, 
                                                             "@(posedge tb_sha256_public.clk)", 
                                                             "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                             45);
        co_await vlSelfRef.__VdlySched.delay(0x00000000000003e8ULL, 
                                             nullptr, 
                                             "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                             45);
        if (VL_UNLIKELY(((0U != vlSelfRef.tb_sha256_public__DOT__dut__DOT__tmp_read_data)))) {
            vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__64__detail = "source_default_must_be_zero"s;
            vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__64__code = "write_read_data"s;
            VL_WRITEF_NX("SHA_FUNC_FAIL code=%s case=%0d %s\n[%0t] %%Fatal: tb_sha256_public.sv:28: Assertion failed in %m: public-port SHA functional suite failed\n",6, 'M',vlSymsp->name(),"tb_sha256_public.fail", 'T',-9
                         , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__64__code)
                         , '~',32,vlSelfRef.tb_sha256_public__DOT__current_case
                         , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__64__detail)
                         , '#',64,VL_TIME_UNITED_Q(1000));
            VL_STOP_MT("/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 28, "", false);
        }
        Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                                "@(negedge tb_sha256_public.clk)");
        co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                             nullptr, 
                                                             "@(negedge tb_sha256_public.clk)", 
                                                             "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                             47);
        vlSelfRef.tb_sha256_public__DOT__cs = 0U;
        vlSelfRef.tb_sha256_public__DOT__we = 0U;
        vlSelfRef.tb_sha256_public__DOT__address = 0U;
        vlSelfRef.tb_sha256_public__DOT__write_data = 0U;
        __Vtask_tb_sha256_public__DOT__basic_protocol__6__n 
            = ((IData)(1U) + __Vtask_tb_sha256_public__DOT__basic_protocol__6__n);
    }
    __Vtask_tb_sha256_public__DOT__basic_protocol__6__n = 0U;
    while (VL_GTS_III(32, 0x00000010U, __Vtask_tb_sha256_public__DOT__basic_protocol__6__n)) {
        __Vtask_tb_sha256_public__DOT__expect_read__65__expected 
            = ((IData)(0x5a5a0000U) + __Vtask_tb_sha256_public__DOT__basic_protocol__6__n);
        __Vtask_tb_sha256_public__DOT__expect_read__65__a 
            = (0x000000ffU & ((IData)(0x10U) + __Vtask_tb_sha256_public__DOT__basic_protocol__6__n));
        __Vtask_tb_sha256_public__DOT__expect_read__65__actual = 0;
        __Vtask_tb_sha256_public__DOT__bus_read__66__a 
            = __Vtask_tb_sha256_public__DOT__expect_read__65__a;
        __Vtask_tb_sha256_public__DOT__bus_read__66__data = 0;
        Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                                "@(negedge tb_sha256_public.clk)");
        co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                             nullptr, 
                                                             "@(negedge tb_sha256_public.clk)", 
                                                             "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                             52);
        vlSelfRef.tb_sha256_public__DOT__cs = 1U;
        vlSelfRef.tb_sha256_public__DOT__we = 0U;
        vlSelfRef.tb_sha256_public__DOT__address = __Vtask_tb_sha256_public__DOT__bus_read__66__a;
        vlSelfRef.tb_sha256_public__DOT__write_data = 0U;
        Vtb_sha256_public___024root____VbeforeTrig_h8ad51a32__0(vlSelf, 
                                                                "@(posedge tb_sha256_public.clk)");
        co_await vlSelfRef.__VtrigSched_h8ad51a32__0.trigger(0U, 
                                                             nullptr, 
                                                             "@(posedge tb_sha256_public.clk)", 
                                                             "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                             53);
        co_await vlSelfRef.__VdlySched.delay(0x00000000000003e8ULL, 
                                             nullptr, 
                                             "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                             53);
        __Vtask_tb_sha256_public__DOT__bus_read__66__data 
            = vlSelfRef.tb_sha256_public__DOT__dut__DOT__tmp_read_data;
        Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                                "@(negedge tb_sha256_public.clk)");
        co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                             nullptr, 
                                                             "@(negedge tb_sha256_public.clk)", 
                                                             "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                             55);
        vlSelfRef.tb_sha256_public__DOT__cs = 0U;
        vlSelfRef.tb_sha256_public__DOT__address = 0U;
        __Vtask_tb_sha256_public__DOT__expect_read__65__actual 
            = __Vtask_tb_sha256_public__DOT__bus_read__66__data;
        if (VL_UNLIKELY(((__Vtask_tb_sha256_public__DOT__expect_read__65__actual 
                          != __Vtask_tb_sha256_public__DOT__expect_read__65__expected)))) {
            VL_SFORMAT_NX(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__67__detail
                          ,"address=%02x expected=%08x observed=%08x",3
                          , '#',8,__Vtask_tb_sha256_public__DOT__expect_read__65__a
                          , '#',32,__Vtask_tb_sha256_public__DOT__expect_read__65__expected
                          , '#',32,__Vtask_tb_sha256_public__DOT__expect_read__65__actual);
            vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__67__code = "register"s;
            VL_WRITEF_NX("SHA_FUNC_FAIL code=%s case=%0d %s\n[%0t] %%Fatal: tb_sha256_public.sv:28: Assertion failed in %m: public-port SHA functional suite failed\n",6, 'M',vlSymsp->name(),"tb_sha256_public.fail", 'T',-9
                         , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__67__code)
                         , '~',32,vlSelfRef.tb_sha256_public__DOT__current_case
                         , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__67__detail)
                         , '#',64,VL_TIME_UNITED_Q(1000));
            VL_STOP_MT("/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 28, "", false);
        }
        __Vtask_tb_sha256_public__DOT__basic_protocol__6__n 
            = ((IData)(1U) + __Vtask_tb_sha256_public__DOT__basic_protocol__6__n);
    }
    vlSelfRef.__Vtask_tb_sha256_public__DOT__protocol__68__name = "block_access"s;
    vlSelfRef.tb_sha256_public__DOT__protocol_count 
        = ((IData)(1U) + vlSelfRef.tb_sha256_public__DOT__protocol_count);
    VL_WRITEF_NX("SHA_FUNC_PROTOCOL name=%s\n",1, 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__protocol__68__name));
    vlSelfRef.__Vtask_tb_sha256_public__DOT__external_reset__69__kind = "clean"s;
    __Vtask_tb_sha256_public__DOT__external_reset__69__tb_sha256_public__DOT__unnamedblk1_1__DOT____Vrepeat0 = 0U;
    __Vtask_tb_sha256_public__DOT__external_reset__69__tb_sha256_public__DOT__unnamedblk1_2__DOT____Vrepeat1 = 0U;
    Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                            "@(negedge tb_sha256_public.clk)");
    co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                         nullptr, 
                                                         "@(negedge tb_sha256_public.clk)", 
                                                         "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                         84);
    vlSelfRef.tb_sha256_public__DOT__cs = 1U;
    vlSelfRef.tb_sha256_public__DOT__we = 0U;
    vlSelfRef.tb_sha256_public__DOT__address = 0x20U;
    vlSelfRef.tb_sha256_public__DOT__write_data = 0U;
    vlSelfRef.tb_sha256_public__DOT__reset_n = 0U;
    co_await vlSelfRef.__VdlySched.delay(0x00000000000003e8ULL, 
                                         nullptr, "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                         85);
    if (VL_UNLIKELY(((0U != vlSelfRef.tb_sha256_public__DOT__dut__DOT__tmp_read_data)))) {
        vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__70__detail = "digest_did_not_clear_off_edge"s;
        vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__70__code = "asynchronous_reset"s;
        VL_WRITEF_NX("SHA_FUNC_FAIL code=%s case=%0d %s\n[%0t] %%Fatal: tb_sha256_public.sv:28: Assertion failed in %m: public-port SHA functional suite failed\n",6, 'M',vlSymsp->name(),"tb_sha256_public.fail", 'T',-9
                     , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__70__code)
                     , '~',32,vlSelfRef.tb_sha256_public__DOT__current_case
                     , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__70__detail)
                     , '#',64,VL_TIME_UNITED_Q(1000));
        VL_STOP_MT("/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 28, "", false);
    }
    vlSelfRef.tb_sha256_public__DOT__cs = 0U;
    vlSelfRef.tb_sha256_public__DOT__address = 0U;
    __Vtask_tb_sha256_public__DOT__external_reset__69__tb_sha256_public__DOT__unnamedblk1_1__DOT____Vrepeat0 = 5U;
    while (VL_LTS_III(32, 0U, __Vtask_tb_sha256_public__DOT__external_reset__69__tb_sha256_public__DOT__unnamedblk1_1__DOT____Vrepeat0)) {
        Vtb_sha256_public___024root____VbeforeTrig_h8ad51a32__0(vlSelf, 
                                                                "@(posedge tb_sha256_public.clk)");
        co_await vlSelfRef.__VtrigSched_h8ad51a32__0.trigger(0U, 
                                                             nullptr, 
                                                             "@(posedge tb_sha256_public.clk)", 
                                                             "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                             88);
        __Vtask_tb_sha256_public__DOT__external_reset__69__tb_sha256_public__DOT__unnamedblk1_1__DOT____Vrepeat0 
            = (__Vtask_tb_sha256_public__DOT__external_reset__69__tb_sha256_public__DOT__unnamedblk1_1__DOT____Vrepeat0 
               - (IData)(1U));
    }
    Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                            "@(negedge tb_sha256_public.clk)");
    co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                         nullptr, 
                                                         "@(negedge tb_sha256_public.clk)", 
                                                         "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                         89);
    vlSelfRef.tb_sha256_public__DOT__reset_n = 1U;
    __Vtask_tb_sha256_public__DOT__external_reset__69__tb_sha256_public__DOT__unnamedblk1_2__DOT____Vrepeat1 = 2U;
    while (VL_LTS_III(32, 0U, __Vtask_tb_sha256_public__DOT__external_reset__69__tb_sha256_public__DOT__unnamedblk1_2__DOT____Vrepeat1)) {
        Vtb_sha256_public___024root____VbeforeTrig_h8ad51a32__0(vlSelf, 
                                                                "@(posedge tb_sha256_public.clk)");
        co_await vlSelfRef.__VtrigSched_h8ad51a32__0.trigger(0U, 
                                                             nullptr, 
                                                             "@(posedge tb_sha256_public.clk)", 
                                                             "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                             90);
        __Vtask_tb_sha256_public__DOT__external_reset__69__tb_sha256_public__DOT__unnamedblk1_2__DOT____Vrepeat1 
            = (__Vtask_tb_sha256_public__DOT__external_reset__69__tb_sha256_public__DOT__unnamedblk1_2__DOT____Vrepeat1 
               - (IData)(1U));
    }
    co_await vlSelfRef.__VdlySched.delay(0x00000000000003e8ULL, 
                                         nullptr, "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                         90);
    __Vtask_tb_sha256_public__DOT__check_reset_registers__71__n = 0;
    __Vtask_tb_sha256_public__DOT__check_reset_registers__71__status = 0;
    __Vtask_tb_sha256_public__DOT__expect_read__72__expected = 4U;
    __Vtask_tb_sha256_public__DOT__expect_read__72__a = 8U;
    __Vtask_tb_sha256_public__DOT__expect_read__72__actual = 0;
    __Vtask_tb_sha256_public__DOT__bus_read__73__a 
        = __Vtask_tb_sha256_public__DOT__expect_read__72__a;
    __Vtask_tb_sha256_public__DOT__bus_read__73__data = 0;
    Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                            "@(negedge tb_sha256_public.clk)");
    co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                         nullptr, 
                                                         "@(negedge tb_sha256_public.clk)", 
                                                         "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                         52);
    vlSelfRef.tb_sha256_public__DOT__cs = 1U;
    vlSelfRef.tb_sha256_public__DOT__we = 0U;
    vlSelfRef.tb_sha256_public__DOT__address = __Vtask_tb_sha256_public__DOT__bus_read__73__a;
    vlSelfRef.tb_sha256_public__DOT__write_data = 0U;
    Vtb_sha256_public___024root____VbeforeTrig_h8ad51a32__0(vlSelf, 
                                                            "@(posedge tb_sha256_public.clk)");
    co_await vlSelfRef.__VtrigSched_h8ad51a32__0.trigger(0U, 
                                                         nullptr, 
                                                         "@(posedge tb_sha256_public.clk)", 
                                                         "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                         53);
    co_await vlSelfRef.__VdlySched.delay(0x00000000000003e8ULL, 
                                         nullptr, "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                         53);
    __Vtask_tb_sha256_public__DOT__bus_read__73__data 
        = vlSelfRef.tb_sha256_public__DOT__dut__DOT__tmp_read_data;
    Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                            "@(negedge tb_sha256_public.clk)");
    co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                         nullptr, 
                                                         "@(negedge tb_sha256_public.clk)", 
                                                         "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                         55);
    vlSelfRef.tb_sha256_public__DOT__cs = 0U;
    vlSelfRef.tb_sha256_public__DOT__address = 0U;
    __Vtask_tb_sha256_public__DOT__expect_read__72__actual 
        = __Vtask_tb_sha256_public__DOT__bus_read__73__data;
    if (VL_UNLIKELY(((__Vtask_tb_sha256_public__DOT__expect_read__72__actual 
                      != __Vtask_tb_sha256_public__DOT__expect_read__72__expected)))) {
        VL_SFORMAT_NX(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__74__detail
                      ,"address=%02x expected=%08x observed=%08x",3
                      , '#',8,__Vtask_tb_sha256_public__DOT__expect_read__72__a
                      , '#',32,__Vtask_tb_sha256_public__DOT__expect_read__72__expected
                      , '#',32,__Vtask_tb_sha256_public__DOT__expect_read__72__actual);
        vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__74__code = "register"s;
        VL_WRITEF_NX("SHA_FUNC_FAIL code=%s case=%0d %s\n[%0t] %%Fatal: tb_sha256_public.sv:28: Assertion failed in %m: public-port SHA functional suite failed\n",6, 'M',vlSymsp->name(),"tb_sha256_public.fail", 'T',-9
                     , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__74__code)
                     , '~',32,vlSelfRef.tb_sha256_public__DOT__current_case
                     , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__74__detail)
                     , '#',64,VL_TIME_UNITED_Q(1000));
        VL_STOP_MT("/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 28, "", false);
    }
    __Vtask_tb_sha256_public__DOT__check_reset_registers__71__n = 0U;
    while (VL_GTS_III(32, 0x00000010U, __Vtask_tb_sha256_public__DOT__check_reset_registers__71__n)) {
        __Vtask_tb_sha256_public__DOT__expect_read__75__expected = 0U;
        __Vtask_tb_sha256_public__DOT__expect_read__75__a 
            = (0x000000ffU & ((IData)(0x10U) + __Vtask_tb_sha256_public__DOT__check_reset_registers__71__n));
        __Vtask_tb_sha256_public__DOT__expect_read__75__actual = 0;
        __Vtask_tb_sha256_public__DOT__bus_read__76__a 
            = __Vtask_tb_sha256_public__DOT__expect_read__75__a;
        __Vtask_tb_sha256_public__DOT__bus_read__76__data = 0;
        Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                                "@(negedge tb_sha256_public.clk)");
        co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                             nullptr, 
                                                             "@(negedge tb_sha256_public.clk)", 
                                                             "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                             52);
        vlSelfRef.tb_sha256_public__DOT__cs = 1U;
        vlSelfRef.tb_sha256_public__DOT__we = 0U;
        vlSelfRef.tb_sha256_public__DOT__address = __Vtask_tb_sha256_public__DOT__bus_read__76__a;
        vlSelfRef.tb_sha256_public__DOT__write_data = 0U;
        Vtb_sha256_public___024root____VbeforeTrig_h8ad51a32__0(vlSelf, 
                                                                "@(posedge tb_sha256_public.clk)");
        co_await vlSelfRef.__VtrigSched_h8ad51a32__0.trigger(0U, 
                                                             nullptr, 
                                                             "@(posedge tb_sha256_public.clk)", 
                                                             "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                             53);
        co_await vlSelfRef.__VdlySched.delay(0x00000000000003e8ULL, 
                                             nullptr, 
                                             "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                             53);
        __Vtask_tb_sha256_public__DOT__bus_read__76__data 
            = vlSelfRef.tb_sha256_public__DOT__dut__DOT__tmp_read_data;
        Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                                "@(negedge tb_sha256_public.clk)");
        co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                             nullptr, 
                                                             "@(negedge tb_sha256_public.clk)", 
                                                             "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                             55);
        vlSelfRef.tb_sha256_public__DOT__cs = 0U;
        vlSelfRef.tb_sha256_public__DOT__address = 0U;
        __Vtask_tb_sha256_public__DOT__expect_read__75__actual 
            = __Vtask_tb_sha256_public__DOT__bus_read__76__data;
        if (VL_UNLIKELY(((__Vtask_tb_sha256_public__DOT__expect_read__75__actual 
                          != __Vtask_tb_sha256_public__DOT__expect_read__75__expected)))) {
            VL_SFORMAT_NX(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__77__detail
                          ,"address=%02x expected=%08x observed=%08x",3
                          , '#',8,__Vtask_tb_sha256_public__DOT__expect_read__75__a
                          , '#',32,__Vtask_tb_sha256_public__DOT__expect_read__75__expected
                          , '#',32,__Vtask_tb_sha256_public__DOT__expect_read__75__actual);
            vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__77__code = "register"s;
            VL_WRITEF_NX("SHA_FUNC_FAIL code=%s case=%0d %s\n[%0t] %%Fatal: tb_sha256_public.sv:28: Assertion failed in %m: public-port SHA functional suite failed\n",6, 'M',vlSymsp->name(),"tb_sha256_public.fail", 'T',-9
                         , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__77__code)
                         , '~',32,vlSelfRef.tb_sha256_public__DOT__current_case
                         , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__77__detail)
                         , '#',64,VL_TIME_UNITED_Q(1000));
            VL_STOP_MT("/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 28, "", false);
        }
        __Vtask_tb_sha256_public__DOT__check_reset_registers__71__n 
            = ((IData)(1U) + __Vtask_tb_sha256_public__DOT__check_reset_registers__71__n);
    }
    __Vtask_tb_sha256_public__DOT__check_reset_registers__71__n = 0U;
    while (VL_GTS_III(32, 8U, __Vtask_tb_sha256_public__DOT__check_reset_registers__71__n)) {
        __Vtask_tb_sha256_public__DOT__expect_read__78__expected = 0U;
        __Vtask_tb_sha256_public__DOT__expect_read__78__a 
            = (0x000000ffU & ((IData)(0x20U) + __Vtask_tb_sha256_public__DOT__check_reset_registers__71__n));
        __Vtask_tb_sha256_public__DOT__expect_read__78__actual = 0;
        __Vtask_tb_sha256_public__DOT__bus_read__79__a 
            = __Vtask_tb_sha256_public__DOT__expect_read__78__a;
        __Vtask_tb_sha256_public__DOT__bus_read__79__data = 0;
        Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                                "@(negedge tb_sha256_public.clk)");
        co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                             nullptr, 
                                                             "@(negedge tb_sha256_public.clk)", 
                                                             "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                             52);
        vlSelfRef.tb_sha256_public__DOT__cs = 1U;
        vlSelfRef.tb_sha256_public__DOT__we = 0U;
        vlSelfRef.tb_sha256_public__DOT__address = __Vtask_tb_sha256_public__DOT__bus_read__79__a;
        vlSelfRef.tb_sha256_public__DOT__write_data = 0U;
        Vtb_sha256_public___024root____VbeforeTrig_h8ad51a32__0(vlSelf, 
                                                                "@(posedge tb_sha256_public.clk)");
        co_await vlSelfRef.__VtrigSched_h8ad51a32__0.trigger(0U, 
                                                             nullptr, 
                                                             "@(posedge tb_sha256_public.clk)", 
                                                             "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                             53);
        co_await vlSelfRef.__VdlySched.delay(0x00000000000003e8ULL, 
                                             nullptr, 
                                             "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                             53);
        __Vtask_tb_sha256_public__DOT__bus_read__79__data 
            = vlSelfRef.tb_sha256_public__DOT__dut__DOT__tmp_read_data;
        Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                                "@(negedge tb_sha256_public.clk)");
        co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                             nullptr, 
                                                             "@(negedge tb_sha256_public.clk)", 
                                                             "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                             55);
        vlSelfRef.tb_sha256_public__DOT__cs = 0U;
        vlSelfRef.tb_sha256_public__DOT__address = 0U;
        __Vtask_tb_sha256_public__DOT__expect_read__78__actual 
            = __Vtask_tb_sha256_public__DOT__bus_read__79__data;
        if (VL_UNLIKELY(((__Vtask_tb_sha256_public__DOT__expect_read__78__actual 
                          != __Vtask_tb_sha256_public__DOT__expect_read__78__expected)))) {
            VL_SFORMAT_NX(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__80__detail
                          ,"address=%02x expected=%08x observed=%08x",3
                          , '#',8,__Vtask_tb_sha256_public__DOT__expect_read__78__a
                          , '#',32,__Vtask_tb_sha256_public__DOT__expect_read__78__expected
                          , '#',32,__Vtask_tb_sha256_public__DOT__expect_read__78__actual);
            vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__80__code = "register"s;
            VL_WRITEF_NX("SHA_FUNC_FAIL code=%s case=%0d %s\n[%0t] %%Fatal: tb_sha256_public.sv:28: Assertion failed in %m: public-port SHA functional suite failed\n",6, 'M',vlSymsp->name(),"tb_sha256_public.fail", 'T',-9
                         , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__80__code)
                         , '~',32,vlSelfRef.tb_sha256_public__DOT__current_case
                         , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__80__detail)
                         , '#',64,VL_TIME_UNITED_Q(1000));
            VL_STOP_MT("/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 28, "", false);
        }
        __Vtask_tb_sha256_public__DOT__check_reset_registers__71__n 
            = ((IData)(1U) + __Vtask_tb_sha256_public__DOT__check_reset_registers__71__n);
    }
    __Vtask_tb_sha256_public__DOT__bus_read__81__a = 9U;
    __Vtask_tb_sha256_public__DOT__bus_read__81__data = 0;
    Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                            "@(negedge tb_sha256_public.clk)");
    co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                         nullptr, 
                                                         "@(negedge tb_sha256_public.clk)", 
                                                         "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                         52);
    vlSelfRef.tb_sha256_public__DOT__cs = 1U;
    vlSelfRef.tb_sha256_public__DOT__we = 0U;
    vlSelfRef.tb_sha256_public__DOT__address = __Vtask_tb_sha256_public__DOT__bus_read__81__a;
    vlSelfRef.tb_sha256_public__DOT__write_data = 0U;
    Vtb_sha256_public___024root____VbeforeTrig_h8ad51a32__0(vlSelf, 
                                                            "@(posedge tb_sha256_public.clk)");
    co_await vlSelfRef.__VtrigSched_h8ad51a32__0.trigger(0U, 
                                                         nullptr, 
                                                         "@(posedge tb_sha256_public.clk)", 
                                                         "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                         53);
    co_await vlSelfRef.__VdlySched.delay(0x00000000000003e8ULL, 
                                         nullptr, "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                         53);
    __Vtask_tb_sha256_public__DOT__bus_read__81__data 
        = vlSelfRef.tb_sha256_public__DOT__dut__DOT__tmp_read_data;
    Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                            "@(negedge tb_sha256_public.clk)");
    co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                         nullptr, 
                                                         "@(negedge tb_sha256_public.clk)", 
                                                         "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                         55);
    vlSelfRef.tb_sha256_public__DOT__cs = 0U;
    vlSelfRef.tb_sha256_public__DOT__address = 0U;
    __Vtask_tb_sha256_public__DOT__check_reset_registers__71__status 
        = __Vtask_tb_sha256_public__DOT__bus_read__81__data;
    if (VL_UNLIKELY(((1U != __Vtask_tb_sha256_public__DOT__check_reset_registers__71__status)))) {
        VL_SFORMAT_NX(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__82__detail
                      ,"observed=%08x",1, '#',32,__Vtask_tb_sha256_public__DOT__check_reset_registers__71__status);
        vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__82__code = "reset_status"s;
        VL_WRITEF_NX("SHA_FUNC_FAIL code=%s case=%0d %s\n[%0t] %%Fatal: tb_sha256_public.sv:28: Assertion failed in %m: public-port SHA functional suite failed\n",6, 'M',vlSymsp->name(),"tb_sha256_public.fail", 'T',-9
                     , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__82__code)
                     , '~',32,vlSelfRef.tb_sha256_public__DOT__current_case
                     , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__82__detail)
                     , '#',64,VL_TIME_UNITED_Q(1000));
        VL_STOP_MT("/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 28, "", false);
    }
    VL_WRITEF_NX("SHA_FUNC_RESET kind=%s\n",1, 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__external_reset__69__kind));
    tb_sha256_public__DOT__i = 0U;
    while (VL_LTS_III(32, tb_sha256_public__DOT__i, vlSelfRef.tb_sha256_public__DOT__total_cases)) {
        tb_sha256_public__DOT__scan = VL_FSCANF_INX(tb_sha256_public__DOT__fd,"%d %d %d %d %h\n",5
                                                    , '#',32,&(vlSelfRef.tb_sha256_public__DOT__file_index)
                                                    , '#',32,&(vlSelfRef.tb_sha256_public__DOT__mode)
                                                    , '#',32,&(vlSelfRef.tb_sha256_public__DOT__reset_kind)
                                                    , '#',32,&(vlSelfRef.tb_sha256_public__DOT__block_count)
                                                    , '#',256,&(vlSelfRef.tb_sha256_public__DOT__expected_digest)) ;
        if (VL_UNLIKELY(((((((5U != tb_sha256_public__DOT__scan) 
                             | (vlSelfRef.tb_sha256_public__DOT__file_index 
                                != tb_sha256_public__DOT__i)) 
                            | ((0x000000e0U != vlSelfRef.tb_sha256_public__DOT__mode) 
                               & (0x00000100U != vlSelfRef.tb_sha256_public__DOT__mode))) 
                           | VL_GTS_III(32, 1U, vlSelfRef.tb_sha256_public__DOT__block_count)) 
                          | VL_LTS_III(32, 0x00000011U, vlSelfRef.tb_sha256_public__DOT__block_count))))) {
            vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__83__detail = "bad_case_header"s;
            vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__83__code = "vectors"s;
            VL_WRITEF_NX("SHA_FUNC_FAIL code=%s case=%0d %s\n[%0t] %%Fatal: tb_sha256_public.sv:28: Assertion failed in %m: public-port SHA functional suite failed\n",6, 'M',vlSymsp->name(),"tb_sha256_public.fail", 'T',-9
                         , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__83__code)
                         , '~',32,vlSelfRef.tb_sha256_public__DOT__current_case
                         , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__83__detail)
                         , '#',64,VL_TIME_UNITED_Q(1000));
            VL_STOP_MT("/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 28, "", false);
        }
        vlSelfRef.tb_sha256_public__DOT__j = 0U;
        while (VL_LTS_III(32, vlSelfRef.tb_sha256_public__DOT__j, vlSelfRef.tb_sha256_public__DOT__block_count)) {
            if (VL_LIKELY((((0x10U >= (0x0000001fU 
                                       & vlSelfRef.tb_sha256_public__DOT__j)) 
                            && (0x10U >= (0x0000001fU 
                                          & vlSelfRef.tb_sha256_public__DOT__j)))))) {
                tb_sha256_public__DOT__scan = VL_FSCANF_INX(tb_sha256_public__DOT__fd,"%h %d\n",2
                                                            , '#',512,&(vlSelfRef.tb_sha256_public__DOT__blocks
                                                                        [
                                                                        (0x0000001fU 
                                                                         & vlSelfRef.tb_sha256_public__DOT__j)])
                                                            , '#',32,&(vlSelfRef.tb_sha256_public__DOT__gaps
                                                                       [
                                                                       (0x0000001fU 
                                                                        & vlSelfRef.tb_sha256_public__DOT__j)])) ;
            } else if (VL_LIKELY(((0x10U >= (0x0000001fU 
                                             & vlSelfRef.tb_sha256_public__DOT__j))))) {
                tb_sha256_public__DOT__scan = VL_FSCANF_INX(tb_sha256_public__DOT__fd,"%h %d\n",2
                                                            , '#',512,&(tb_sha256_public__DOT____Vlvbound_h51009b81__0)
                                                            , '#',32,&(vlSelfRef.tb_sha256_public__DOT__gaps
                                                                       [
                                                                       (0x0000001fU 
                                                                        & vlSelfRef.tb_sha256_public__DOT__j)])) ;
            } else {
                tb_sha256_public__DOT__scan = VL_FSCANF_INX(tb_sha256_public__DOT__fd,"%h %d\n",2
                                                            , '#',512,&(tb_sha256_public__DOT____Vlvbound_h51009b81__0)
                                                            , '#',32,&(tb_sha256_public__DOT____Vlvbound_hc179f4f5__0)) ;
            }
            if (VL_UNLIKELY(((((2U != tb_sha256_public__DOT__scan) 
                               | VL_GTS_III(32, 0U, 
                                            ((0x10U 
                                              >= (0x0000001fU 
                                                  & vlSelfRef.tb_sha256_public__DOT__j))
                                              ? vlSelfRef.tb_sha256_public__DOT__gaps
                                             [(0x0000001fU 
                                               & vlSelfRef.tb_sha256_public__DOT__j)]
                                              : 0U))) 
                              | VL_LTS_III(32, 5U, 
                                           ((0x10U 
                                             >= (0x0000001fU 
                                                 & vlSelfRef.tb_sha256_public__DOT__j))
                                             ? vlSelfRef.tb_sha256_public__DOT__gaps
                                            [(0x0000001fU 
                                              & vlSelfRef.tb_sha256_public__DOT__j)]
                                             : 0U)))))) {
                vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__84__detail = "bad_block_or_schedule"s;
                vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__84__code = "vectors"s;
                VL_WRITEF_NX("SHA_FUNC_FAIL code=%s case=%0d %s\n[%0t] %%Fatal: tb_sha256_public.sv:28: Assertion failed in %m: public-port SHA functional suite failed\n",6, 'M',vlSymsp->name(),"tb_sha256_public.fail", 'T',-9
                             , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__84__code)
                             , '~',32,vlSelfRef.tb_sha256_public__DOT__current_case
                             , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__84__detail)
                             , '#',64,VL_TIME_UNITED_Q(1000));
                VL_STOP_MT("/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 28, "", false);
            }
            vlSelfRef.tb_sha256_public__DOT__j = ((IData)(1U) 
                                                  + vlSelfRef.tb_sha256_public__DOT__j);
        }
        vlSelfRef.tb_sha256_public__DOT__current_case 
            = tb_sha256_public__DOT__i;
        vlSelfRef.tb_sha256_public__DOT__case_start 
            = vlSelfRef.tb_sha256_public__DOT__cycles;
        VL_WRITEF_NX("SHA_FUNC_CASE_BEGIN index=%0d mode=%0d blocks=%0d\n",3
                     , '~',32,tb_sha256_public__DOT__i
                     , '~',32,vlSelfRef.tb_sha256_public__DOT__mode
                     , '~',32,vlSelfRef.tb_sha256_public__DOT__block_count);
        if (VL_UNLIKELY(((1U == vlSelfRef.tb_sha256_public__DOT__reset_kind)))) {
            __Vtask_tb_sha256_public__DOT__idle__85__count = 0x00000014U;
            __Vtask_tb_sha256_public__DOT__idle__85__n = 0;
            __Vtask_tb_sha256_public__DOT__idle__85__n = 0U;
            while (VL_LTS_III(32, __Vtask_tb_sha256_public__DOT__idle__85__n, __Vtask_tb_sha256_public__DOT__idle__85__count)) {
                Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                                        "@(negedge tb_sha256_public.clk)");
                co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                                     nullptr, 
                                                                     "@(negedge tb_sha256_public.clk)", 
                                                                     "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                                     68);
                vlSelfRef.tb_sha256_public__DOT__cs = 0U;
                vlSelfRef.tb_sha256_public__DOT__we = 0U;
                vlSelfRef.tb_sha256_public__DOT__address = 0U;
                vlSelfRef.tb_sha256_public__DOT__write_data = 0U;
                __Vtask_tb_sha256_public__DOT__idle__85__n 
                    = ((IData)(1U) + __Vtask_tb_sha256_public__DOT__idle__85__n);
            }
            vlSelfRef.__Vtask_tb_sha256_public__DOT__external_reset__86__kind = "idle"s;
            __Vtask_tb_sha256_public__DOT__external_reset__86__tb_sha256_public__DOT__unnamedblk1_1__DOT____Vrepeat0 = 0U;
            __Vtask_tb_sha256_public__DOT__external_reset__86__tb_sha256_public__DOT__unnamedblk1_2__DOT____Vrepeat1 = 0U;
            Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                                    "@(negedge tb_sha256_public.clk)");
            co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                                 nullptr, 
                                                                 "@(negedge tb_sha256_public.clk)", 
                                                                 "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                                 84);
            vlSelfRef.tb_sha256_public__DOT__cs = 1U;
            vlSelfRef.tb_sha256_public__DOT__we = 0U;
            vlSelfRef.tb_sha256_public__DOT__address = 0x20U;
            vlSelfRef.tb_sha256_public__DOT__write_data = 0U;
            vlSelfRef.tb_sha256_public__DOT__reset_n = 0U;
            co_await vlSelfRef.__VdlySched.delay(0x00000000000003e8ULL, 
                                                 nullptr, 
                                                 "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                 85);
            if (VL_UNLIKELY(((0U != vlSelfRef.tb_sha256_public__DOT__dut__DOT__tmp_read_data)))) {
                vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__87__detail = "digest_did_not_clear_off_edge"s;
                vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__87__code = "asynchronous_reset"s;
                VL_WRITEF_NX("SHA_FUNC_FAIL code=%s case=%0d %s\n[%0t] %%Fatal: tb_sha256_public.sv:28: Assertion failed in %m: public-port SHA functional suite failed\n",6, 'M',vlSymsp->name(),"tb_sha256_public.fail", 'T',-9
                             , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__87__code)
                             , '~',32,vlSelfRef.tb_sha256_public__DOT__current_case
                             , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__87__detail)
                             , '#',64,VL_TIME_UNITED_Q(1000));
                VL_STOP_MT("/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 28, "", false);
            }
            vlSelfRef.tb_sha256_public__DOT__cs = 0U;
            vlSelfRef.tb_sha256_public__DOT__address = 0U;
            __Vtask_tb_sha256_public__DOT__external_reset__86__tb_sha256_public__DOT__unnamedblk1_1__DOT____Vrepeat0 = 5U;
            while (VL_LTS_III(32, 0U, __Vtask_tb_sha256_public__DOT__external_reset__86__tb_sha256_public__DOT__unnamedblk1_1__DOT____Vrepeat0)) {
                Vtb_sha256_public___024root____VbeforeTrig_h8ad51a32__0(vlSelf, 
                                                                        "@(posedge tb_sha256_public.clk)");
                co_await vlSelfRef.__VtrigSched_h8ad51a32__0.trigger(0U, 
                                                                     nullptr, 
                                                                     "@(posedge tb_sha256_public.clk)", 
                                                                     "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                                     88);
                __Vtask_tb_sha256_public__DOT__external_reset__86__tb_sha256_public__DOT__unnamedblk1_1__DOT____Vrepeat0 
                    = (__Vtask_tb_sha256_public__DOT__external_reset__86__tb_sha256_public__DOT__unnamedblk1_1__DOT____Vrepeat0 
                       - (IData)(1U));
            }
            Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                                    "@(negedge tb_sha256_public.clk)");
            co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                                 nullptr, 
                                                                 "@(negedge tb_sha256_public.clk)", 
                                                                 "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                                 89);
            vlSelfRef.tb_sha256_public__DOT__reset_n = 1U;
            __Vtask_tb_sha256_public__DOT__external_reset__86__tb_sha256_public__DOT__unnamedblk1_2__DOT____Vrepeat1 = 2U;
            while (VL_LTS_III(32, 0U, __Vtask_tb_sha256_public__DOT__external_reset__86__tb_sha256_public__DOT__unnamedblk1_2__DOT____Vrepeat1)) {
                Vtb_sha256_public___024root____VbeforeTrig_h8ad51a32__0(vlSelf, 
                                                                        "@(posedge tb_sha256_public.clk)");
                co_await vlSelfRef.__VtrigSched_h8ad51a32__0.trigger(0U, 
                                                                     nullptr, 
                                                                     "@(posedge tb_sha256_public.clk)", 
                                                                     "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                                     90);
                __Vtask_tb_sha256_public__DOT__external_reset__86__tb_sha256_public__DOT__unnamedblk1_2__DOT____Vrepeat1 
                    = (__Vtask_tb_sha256_public__DOT__external_reset__86__tb_sha256_public__DOT__unnamedblk1_2__DOT____Vrepeat1 
                       - (IData)(1U));
            }
            co_await vlSelfRef.__VdlySched.delay(0x00000000000003e8ULL, 
                                                 nullptr, 
                                                 "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                 90);
            __Vtask_tb_sha256_public__DOT__check_reset_registers__88__n = 0;
            __Vtask_tb_sha256_public__DOT__check_reset_registers__88__status = 0;
            __Vtask_tb_sha256_public__DOT__expect_read__89__expected = 4U;
            __Vtask_tb_sha256_public__DOT__expect_read__89__a = 8U;
            __Vtask_tb_sha256_public__DOT__expect_read__89__actual = 0;
            __Vtask_tb_sha256_public__DOT__bus_read__90__a 
                = __Vtask_tb_sha256_public__DOT__expect_read__89__a;
            __Vtask_tb_sha256_public__DOT__bus_read__90__data = 0;
            Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                                    "@(negedge tb_sha256_public.clk)");
            co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                                 nullptr, 
                                                                 "@(negedge tb_sha256_public.clk)", 
                                                                 "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                                 52);
            vlSelfRef.tb_sha256_public__DOT__cs = 1U;
            vlSelfRef.tb_sha256_public__DOT__we = 0U;
            vlSelfRef.tb_sha256_public__DOT__address 
                = __Vtask_tb_sha256_public__DOT__bus_read__90__a;
            vlSelfRef.tb_sha256_public__DOT__write_data = 0U;
            Vtb_sha256_public___024root____VbeforeTrig_h8ad51a32__0(vlSelf, 
                                                                    "@(posedge tb_sha256_public.clk)");
            co_await vlSelfRef.__VtrigSched_h8ad51a32__0.trigger(0U, 
                                                                 nullptr, 
                                                                 "@(posedge tb_sha256_public.clk)", 
                                                                 "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                                 53);
            co_await vlSelfRef.__VdlySched.delay(0x00000000000003e8ULL, 
                                                 nullptr, 
                                                 "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                 53);
            __Vtask_tb_sha256_public__DOT__bus_read__90__data 
                = vlSelfRef.tb_sha256_public__DOT__dut__DOT__tmp_read_data;
            Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                                    "@(negedge tb_sha256_public.clk)");
            co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                                 nullptr, 
                                                                 "@(negedge tb_sha256_public.clk)", 
                                                                 "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                                 55);
            vlSelfRef.tb_sha256_public__DOT__cs = 0U;
            vlSelfRef.tb_sha256_public__DOT__address = 0U;
            __Vtask_tb_sha256_public__DOT__expect_read__89__actual 
                = __Vtask_tb_sha256_public__DOT__bus_read__90__data;
            if (VL_UNLIKELY(((__Vtask_tb_sha256_public__DOT__expect_read__89__actual 
                              != __Vtask_tb_sha256_public__DOT__expect_read__89__expected)))) {
                VL_SFORMAT_NX(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__91__detail
                              ,"address=%02x expected=%08x observed=%08x",3
                              , '#',8,__Vtask_tb_sha256_public__DOT__expect_read__89__a
                              , '#',32,__Vtask_tb_sha256_public__DOT__expect_read__89__expected
                              , '#',32,__Vtask_tb_sha256_public__DOT__expect_read__89__actual);
                vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__91__code = "register"s;
                VL_WRITEF_NX("SHA_FUNC_FAIL code=%s case=%0d %s\n[%0t] %%Fatal: tb_sha256_public.sv:28: Assertion failed in %m: public-port SHA functional suite failed\n",6, 'M',vlSymsp->name(),"tb_sha256_public.fail", 'T',-9
                             , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__91__code)
                             , '~',32,vlSelfRef.tb_sha256_public__DOT__current_case
                             , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__91__detail)
                             , '#',64,VL_TIME_UNITED_Q(1000));
                VL_STOP_MT("/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 28, "", false);
            }
            __Vtask_tb_sha256_public__DOT__check_reset_registers__88__n = 0U;
            while (VL_GTS_III(32, 0x00000010U, __Vtask_tb_sha256_public__DOT__check_reset_registers__88__n)) {
                __Vtask_tb_sha256_public__DOT__expect_read__92__expected = 0U;
                __Vtask_tb_sha256_public__DOT__expect_read__92__a 
                    = (0x000000ffU & ((IData)(0x10U) 
                                      + __Vtask_tb_sha256_public__DOT__check_reset_registers__88__n));
                __Vtask_tb_sha256_public__DOT__expect_read__92__actual = 0;
                __Vtask_tb_sha256_public__DOT__bus_read__93__a 
                    = __Vtask_tb_sha256_public__DOT__expect_read__92__a;
                __Vtask_tb_sha256_public__DOT__bus_read__93__data = 0;
                Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                                        "@(negedge tb_sha256_public.clk)");
                co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                                     nullptr, 
                                                                     "@(negedge tb_sha256_public.clk)", 
                                                                     "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                                     52);
                vlSelfRef.tb_sha256_public__DOT__cs = 1U;
                vlSelfRef.tb_sha256_public__DOT__we = 0U;
                vlSelfRef.tb_sha256_public__DOT__address 
                    = __Vtask_tb_sha256_public__DOT__bus_read__93__a;
                vlSelfRef.tb_sha256_public__DOT__write_data = 0U;
                Vtb_sha256_public___024root____VbeforeTrig_h8ad51a32__0(vlSelf, 
                                                                        "@(posedge tb_sha256_public.clk)");
                co_await vlSelfRef.__VtrigSched_h8ad51a32__0.trigger(0U, 
                                                                     nullptr, 
                                                                     "@(posedge tb_sha256_public.clk)", 
                                                                     "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                                     53);
                co_await vlSelfRef.__VdlySched.delay(0x00000000000003e8ULL, 
                                                     nullptr, 
                                                     "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                     53);
                __Vtask_tb_sha256_public__DOT__bus_read__93__data 
                    = vlSelfRef.tb_sha256_public__DOT__dut__DOT__tmp_read_data;
                Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                                        "@(negedge tb_sha256_public.clk)");
                co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                                     nullptr, 
                                                                     "@(negedge tb_sha256_public.clk)", 
                                                                     "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                                     55);
                vlSelfRef.tb_sha256_public__DOT__cs = 0U;
                vlSelfRef.tb_sha256_public__DOT__address = 0U;
                __Vtask_tb_sha256_public__DOT__expect_read__92__actual 
                    = __Vtask_tb_sha256_public__DOT__bus_read__93__data;
                if (VL_UNLIKELY(((__Vtask_tb_sha256_public__DOT__expect_read__92__actual 
                                  != __Vtask_tb_sha256_public__DOT__expect_read__92__expected)))) {
                    VL_SFORMAT_NX(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__94__detail
                                  ,"address=%02x expected=%08x observed=%08x",3
                                  , '#',8,__Vtask_tb_sha256_public__DOT__expect_read__92__a
                                  , '#',32,__Vtask_tb_sha256_public__DOT__expect_read__92__expected
                                  , '#',32,__Vtask_tb_sha256_public__DOT__expect_read__92__actual);
                    vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__94__code = "register"s;
                    VL_WRITEF_NX("SHA_FUNC_FAIL code=%s case=%0d %s\n[%0t] %%Fatal: tb_sha256_public.sv:28: Assertion failed in %m: public-port SHA functional suite failed\n",6, 'M',vlSymsp->name(),"tb_sha256_public.fail", 'T',-9
                                 , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__94__code)
                                 , '~',32,vlSelfRef.tb_sha256_public__DOT__current_case
                                 , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__94__detail)
                                 , '#',64,VL_TIME_UNITED_Q(1000));
                    VL_STOP_MT("/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 28, "", false);
                }
                __Vtask_tb_sha256_public__DOT__check_reset_registers__88__n 
                    = ((IData)(1U) + __Vtask_tb_sha256_public__DOT__check_reset_registers__88__n);
            }
            __Vtask_tb_sha256_public__DOT__check_reset_registers__88__n = 0U;
            while (VL_GTS_III(32, 8U, __Vtask_tb_sha256_public__DOT__check_reset_registers__88__n)) {
                __Vtask_tb_sha256_public__DOT__expect_read__95__expected = 0U;
                __Vtask_tb_sha256_public__DOT__expect_read__95__a 
                    = (0x000000ffU & ((IData)(0x20U) 
                                      + __Vtask_tb_sha256_public__DOT__check_reset_registers__88__n));
                __Vtask_tb_sha256_public__DOT__expect_read__95__actual = 0;
                __Vtask_tb_sha256_public__DOT__bus_read__96__a 
                    = __Vtask_tb_sha256_public__DOT__expect_read__95__a;
                __Vtask_tb_sha256_public__DOT__bus_read__96__data = 0;
                Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                                        "@(negedge tb_sha256_public.clk)");
                co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                                     nullptr, 
                                                                     "@(negedge tb_sha256_public.clk)", 
                                                                     "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                                     52);
                vlSelfRef.tb_sha256_public__DOT__cs = 1U;
                vlSelfRef.tb_sha256_public__DOT__we = 0U;
                vlSelfRef.tb_sha256_public__DOT__address 
                    = __Vtask_tb_sha256_public__DOT__bus_read__96__a;
                vlSelfRef.tb_sha256_public__DOT__write_data = 0U;
                Vtb_sha256_public___024root____VbeforeTrig_h8ad51a32__0(vlSelf, 
                                                                        "@(posedge tb_sha256_public.clk)");
                co_await vlSelfRef.__VtrigSched_h8ad51a32__0.trigger(0U, 
                                                                     nullptr, 
                                                                     "@(posedge tb_sha256_public.clk)", 
                                                                     "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                                     53);
                co_await vlSelfRef.__VdlySched.delay(0x00000000000003e8ULL, 
                                                     nullptr, 
                                                     "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                     53);
                __Vtask_tb_sha256_public__DOT__bus_read__96__data 
                    = vlSelfRef.tb_sha256_public__DOT__dut__DOT__tmp_read_data;
                Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                                        "@(negedge tb_sha256_public.clk)");
                co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                                     nullptr, 
                                                                     "@(negedge tb_sha256_public.clk)", 
                                                                     "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                                     55);
                vlSelfRef.tb_sha256_public__DOT__cs = 0U;
                vlSelfRef.tb_sha256_public__DOT__address = 0U;
                __Vtask_tb_sha256_public__DOT__expect_read__95__actual 
                    = __Vtask_tb_sha256_public__DOT__bus_read__96__data;
                if (VL_UNLIKELY(((__Vtask_tb_sha256_public__DOT__expect_read__95__actual 
                                  != __Vtask_tb_sha256_public__DOT__expect_read__95__expected)))) {
                    VL_SFORMAT_NX(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__97__detail
                                  ,"address=%02x expected=%08x observed=%08x",3
                                  , '#',8,__Vtask_tb_sha256_public__DOT__expect_read__95__a
                                  , '#',32,__Vtask_tb_sha256_public__DOT__expect_read__95__expected
                                  , '#',32,__Vtask_tb_sha256_public__DOT__expect_read__95__actual);
                    vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__97__code = "register"s;
                    VL_WRITEF_NX("SHA_FUNC_FAIL code=%s case=%0d %s\n[%0t] %%Fatal: tb_sha256_public.sv:28: Assertion failed in %m: public-port SHA functional suite failed\n",6, 'M',vlSymsp->name(),"tb_sha256_public.fail", 'T',-9
                                 , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__97__code)
                                 , '~',32,vlSelfRef.tb_sha256_public__DOT__current_case
                                 , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__97__detail)
                                 , '#',64,VL_TIME_UNITED_Q(1000));
                    VL_STOP_MT("/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 28, "", false);
                }
                __Vtask_tb_sha256_public__DOT__check_reset_registers__88__n 
                    = ((IData)(1U) + __Vtask_tb_sha256_public__DOT__check_reset_registers__88__n);
            }
            __Vtask_tb_sha256_public__DOT__bus_read__98__a = 9U;
            __Vtask_tb_sha256_public__DOT__bus_read__98__data = 0;
            Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                                    "@(negedge tb_sha256_public.clk)");
            co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                                 nullptr, 
                                                                 "@(negedge tb_sha256_public.clk)", 
                                                                 "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                                 52);
            vlSelfRef.tb_sha256_public__DOT__cs = 1U;
            vlSelfRef.tb_sha256_public__DOT__we = 0U;
            vlSelfRef.tb_sha256_public__DOT__address 
                = __Vtask_tb_sha256_public__DOT__bus_read__98__a;
            vlSelfRef.tb_sha256_public__DOT__write_data = 0U;
            Vtb_sha256_public___024root____VbeforeTrig_h8ad51a32__0(vlSelf, 
                                                                    "@(posedge tb_sha256_public.clk)");
            co_await vlSelfRef.__VtrigSched_h8ad51a32__0.trigger(0U, 
                                                                 nullptr, 
                                                                 "@(posedge tb_sha256_public.clk)", 
                                                                 "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                                 53);
            co_await vlSelfRef.__VdlySched.delay(0x00000000000003e8ULL, 
                                                 nullptr, 
                                                 "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                 53);
            __Vtask_tb_sha256_public__DOT__bus_read__98__data 
                = vlSelfRef.tb_sha256_public__DOT__dut__DOT__tmp_read_data;
            Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                                    "@(negedge tb_sha256_public.clk)");
            co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                                 nullptr, 
                                                                 "@(negedge tb_sha256_public.clk)", 
                                                                 "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                                 55);
            vlSelfRef.tb_sha256_public__DOT__cs = 0U;
            vlSelfRef.tb_sha256_public__DOT__address = 0U;
            __Vtask_tb_sha256_public__DOT__check_reset_registers__88__status 
                = __Vtask_tb_sha256_public__DOT__bus_read__98__data;
            if (VL_UNLIKELY(((1U != __Vtask_tb_sha256_public__DOT__check_reset_registers__88__status)))) {
                VL_SFORMAT_NX(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__99__detail
                              ,"observed=%08x",1, '#',32,__Vtask_tb_sha256_public__DOT__check_reset_registers__88__status);
                vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__99__code = "reset_status"s;
                VL_WRITEF_NX("SHA_FUNC_FAIL code=%s case=%0d %s\n[%0t] %%Fatal: tb_sha256_public.sv:28: Assertion failed in %m: public-port SHA functional suite failed\n",6, 'M',vlSymsp->name(),"tb_sha256_public.fail", 'T',-9
                             , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__99__code)
                             , '~',32,vlSelfRef.tb_sha256_public__DOT__current_case
                             , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__99__detail)
                             , '#',64,VL_TIME_UNITED_Q(1000));
                VL_STOP_MT("/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 28, "", false);
            }
            VL_WRITEF_NX("SHA_FUNC_RESET kind=%s\n",1
                         , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__external_reset__86__kind));
            vlSelfRef.__Vtask_tb_sha256_public__DOT__protocol__100__name = "reset_idle"s;
            vlSelfRef.tb_sha256_public__DOT__protocol_count 
                = ((IData)(1U) + vlSelfRef.tb_sha256_public__DOT__protocol_count);
            VL_WRITEF_NX("SHA_FUNC_PROTOCOL name=%s\n",1
                         , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__protocol__100__name));
        } else if (VL_UNLIKELY(((2U == vlSelfRef.tb_sha256_public__DOT__reset_kind)))) {
            __Vtask_tb_sha256_public__DOT__load_block__101__block_value[0U] 
                = vlSelfRef.tb_sha256_public__DOT__blocks[0U][0U];
            __Vtask_tb_sha256_public__DOT__load_block__101__block_value[1U] 
                = vlSelfRef.tb_sha256_public__DOT__blocks[0U][1U];
            __Vtask_tb_sha256_public__DOT__load_block__101__block_value[2U] 
                = vlSelfRef.tb_sha256_public__DOT__blocks[0U][2U];
            __Vtask_tb_sha256_public__DOT__load_block__101__block_value[3U] 
                = vlSelfRef.tb_sha256_public__DOT__blocks[0U][3U];
            __Vtask_tb_sha256_public__DOT__load_block__101__block_value[4U] 
                = vlSelfRef.tb_sha256_public__DOT__blocks[0U][4U];
            __Vtask_tb_sha256_public__DOT__load_block__101__block_value[5U] 
                = vlSelfRef.tb_sha256_public__DOT__blocks[0U][5U];
            __Vtask_tb_sha256_public__DOT__load_block__101__block_value[6U] 
                = vlSelfRef.tb_sha256_public__DOT__blocks[0U][6U];
            __Vtask_tb_sha256_public__DOT__load_block__101__block_value[7U] 
                = vlSelfRef.tb_sha256_public__DOT__blocks[0U][7U];
            __Vtask_tb_sha256_public__DOT__load_block__101__block_value[8U] 
                = vlSelfRef.tb_sha256_public__DOT__blocks[0U][8U];
            __Vtask_tb_sha256_public__DOT__load_block__101__block_value[9U] 
                = vlSelfRef.tb_sha256_public__DOT__blocks[0U][9U];
            __Vtask_tb_sha256_public__DOT__load_block__101__block_value[10U] 
                = vlSelfRef.tb_sha256_public__DOT__blocks[0U][10U];
            __Vtask_tb_sha256_public__DOT__load_block__101__block_value[11U] 
                = vlSelfRef.tb_sha256_public__DOT__blocks[0U][11U];
            __Vtask_tb_sha256_public__DOT__load_block__101__block_value[12U] 
                = vlSelfRef.tb_sha256_public__DOT__blocks[0U][12U];
            __Vtask_tb_sha256_public__DOT__load_block__101__block_value[13U] 
                = vlSelfRef.tb_sha256_public__DOT__blocks[0U][13U];
            __Vtask_tb_sha256_public__DOT__load_block__101__block_value[14U] 
                = vlSelfRef.tb_sha256_public__DOT__blocks[0U][14U];
            __Vtask_tb_sha256_public__DOT__load_block__101__block_value[15U] 
                = vlSelfRef.tb_sha256_public__DOT__blocks[0U][15U];
            __Vtask_tb_sha256_public__DOT__load_block__101__n = 0;
            __Vtask_tb_sha256_public__DOT__load_block__101__word_value = 0;
            __Vtask_tb_sha256_public__DOT__load_block__101__n = 0U;
            while (VL_GTS_III(32, 0x00000010U, __Vtask_tb_sha256_public__DOT__load_block__101__n)) {
                __Vtask_tb_sha256_public__DOT__bus_write__102__data 
                    = (((0U == (0x0000001fU & (((IData)(0x01ffU) 
                                                - (__Vtask_tb_sha256_public__DOT__load_block__101__n 
                                                   << 5U)) 
                                               - (IData)(0x001fU))))
                         ? 0U : (__Vtask_tb_sha256_public__DOT__load_block__101__block_value
                                 [(((IData)(0x0000001fU) 
                                    + (0x000001ffU 
                                       & (((IData)(0x01ffU) 
                                           - (__Vtask_tb_sha256_public__DOT__load_block__101__n 
                                              << 5U)) 
                                          - (IData)(0x001fU)))) 
                                   >> 5U)] << ((IData)(0x00000020U) 
                                               - (0x0000001fU 
                                                  & (((IData)(0x01ffU) 
                                                      - 
                                                      (__Vtask_tb_sha256_public__DOT__load_block__101__n 
                                                       << 5U)) 
                                                     - (IData)(0x001fU)))))) 
                       | (__Vtask_tb_sha256_public__DOT__load_block__101__block_value
                          [(0x0000000fU & ((((IData)(0x01ffU) 
                                             - (__Vtask_tb_sha256_public__DOT__load_block__101__n 
                                                << 5U)) 
                                            - (IData)(0x001fU)) 
                                           >> 5U))] 
                          >> (0x0000001fU & (((IData)(0x01ffU) 
                                              - (__Vtask_tb_sha256_public__DOT__load_block__101__n 
                                                 << 5U)) 
                                             - (IData)(0x001fU)))));
                __Vtask_tb_sha256_public__DOT__bus_write__102__a 
                    = (0x000000ffU & ((IData)(0x10U) 
                                      + __Vtask_tb_sha256_public__DOT__load_block__101__n));
                Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                                        "@(negedge tb_sha256_public.clk)");
                co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                                     nullptr, 
                                                                     "@(negedge tb_sha256_public.clk)", 
                                                                     "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                                     44);
                vlSelfRef.tb_sha256_public__DOT__cs = 1U;
                vlSelfRef.tb_sha256_public__DOT__we = 1U;
                vlSelfRef.tb_sha256_public__DOT__address 
                    = __Vtask_tb_sha256_public__DOT__bus_write__102__a;
                vlSelfRef.tb_sha256_public__DOT__write_data 
                    = __Vtask_tb_sha256_public__DOT__bus_write__102__data;
                Vtb_sha256_public___024root____VbeforeTrig_h8ad51a32__0(vlSelf, 
                                                                        "@(posedge tb_sha256_public.clk)");
                co_await vlSelfRef.__VtrigSched_h8ad51a32__0.trigger(0U, 
                                                                     nullptr, 
                                                                     "@(posedge tb_sha256_public.clk)", 
                                                                     "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                                     45);
                co_await vlSelfRef.__VdlySched.delay(0x00000000000003e8ULL, 
                                                     nullptr, 
                                                     "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                     45);
                if (VL_UNLIKELY(((0U != vlSelfRef.tb_sha256_public__DOT__dut__DOT__tmp_read_data)))) {
                    vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__103__detail = "source_default_must_be_zero"s;
                    vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__103__code = "write_read_data"s;
                    VL_WRITEF_NX("SHA_FUNC_FAIL code=%s case=%0d %s\n[%0t] %%Fatal: tb_sha256_public.sv:28: Assertion failed in %m: public-port SHA functional suite failed\n",6, 'M',vlSymsp->name(),"tb_sha256_public.fail", 'T',-9
                                 , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__103__code)
                                 , '~',32,vlSelfRef.tb_sha256_public__DOT__current_case
                                 , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__103__detail)
                                 , '#',64,VL_TIME_UNITED_Q(1000));
                    VL_STOP_MT("/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 28, "", false);
                }
                Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                                        "@(negedge tb_sha256_public.clk)");
                co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                                     nullptr, 
                                                                     "@(negedge tb_sha256_public.clk)", 
                                                                     "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                                     47);
                vlSelfRef.tb_sha256_public__DOT__cs = 0U;
                vlSelfRef.tb_sha256_public__DOT__we = 0U;
                vlSelfRef.tb_sha256_public__DOT__address = 0U;
                vlSelfRef.tb_sha256_public__DOT__write_data = 0U;
                __Vtask_tb_sha256_public__DOT__load_block__101__n 
                    = ((IData)(1U) + __Vtask_tb_sha256_public__DOT__load_block__101__n);
            }
            __Vtask_tb_sha256_public__DOT__load_block__101__n = 0U;
            while (VL_GTS_III(32, 0x00000010U, __Vtask_tb_sha256_public__DOT__load_block__101__n)) {
                __Vtask_tb_sha256_public__DOT__bus_read__104__a 
                    = (0x000000ffU & ((IData)(0x10U) 
                                      + __Vtask_tb_sha256_public__DOT__load_block__101__n));
                __Vtask_tb_sha256_public__DOT__bus_read__104__data = 0;
                Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                                        "@(negedge tb_sha256_public.clk)");
                co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                                     nullptr, 
                                                                     "@(negedge tb_sha256_public.clk)", 
                                                                     "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                                     52);
                vlSelfRef.tb_sha256_public__DOT__cs = 1U;
                vlSelfRef.tb_sha256_public__DOT__we = 0U;
                vlSelfRef.tb_sha256_public__DOT__address 
                    = __Vtask_tb_sha256_public__DOT__bus_read__104__a;
                vlSelfRef.tb_sha256_public__DOT__write_data = 0U;
                Vtb_sha256_public___024root____VbeforeTrig_h8ad51a32__0(vlSelf, 
                                                                        "@(posedge tb_sha256_public.clk)");
                co_await vlSelfRef.__VtrigSched_h8ad51a32__0.trigger(0U, 
                                                                     nullptr, 
                                                                     "@(posedge tb_sha256_public.clk)", 
                                                                     "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                                     53);
                co_await vlSelfRef.__VdlySched.delay(0x00000000000003e8ULL, 
                                                     nullptr, 
                                                     "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                     53);
                __Vtask_tb_sha256_public__DOT__bus_read__104__data 
                    = vlSelfRef.tb_sha256_public__DOT__dut__DOT__tmp_read_data;
                Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                                        "@(negedge tb_sha256_public.clk)");
                co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                                     nullptr, 
                                                                     "@(negedge tb_sha256_public.clk)", 
                                                                     "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                                     55);
                vlSelfRef.tb_sha256_public__DOT__cs = 0U;
                vlSelfRef.tb_sha256_public__DOT__address = 0U;
                __Vtask_tb_sha256_public__DOT__load_block__101__word_value 
                    = __Vtask_tb_sha256_public__DOT__bus_read__104__data;
                if (VL_UNLIKELY(((__Vtask_tb_sha256_public__DOT__load_block__101__word_value 
                                  != (((0U == (0x0000001fU 
                                               & (((IData)(0x01ffU) 
                                                   - 
                                                   (__Vtask_tb_sha256_public__DOT__load_block__101__n 
                                                    << 5U)) 
                                                  - (IData)(0x001fU))))
                                        ? 0U : (__Vtask_tb_sha256_public__DOT__load_block__101__block_value
                                                [(((IData)(0x0000001fU) 
                                                   + 
                                                   (0x000001ffU 
                                                    & (((IData)(0x01ffU) 
                                                        - 
                                                        (__Vtask_tb_sha256_public__DOT__load_block__101__n 
                                                         << 5U)) 
                                                       - (IData)(0x001fU)))) 
                                                  >> 5U)] 
                                                << 
                                                ((IData)(0x00000020U) 
                                                 - 
                                                 (0x0000001fU 
                                                  & (((IData)(0x01ffU) 
                                                      - 
                                                      (__Vtask_tb_sha256_public__DOT__load_block__101__n 
                                                       << 5U)) 
                                                     - (IData)(0x001fU)))))) 
                                      | (__Vtask_tb_sha256_public__DOT__load_block__101__block_value
                                         [(0x0000000fU 
                                           & ((((IData)(0x01ffU) 
                                                - (__Vtask_tb_sha256_public__DOT__load_block__101__n 
                                                   << 5U)) 
                                               - (IData)(0x001fU)) 
                                              >> 5U))] 
                                         >> (0x0000001fU 
                                             & (((IData)(0x01ffU) 
                                                 - 
                                                 (__Vtask_tb_sha256_public__DOT__load_block__101__n 
                                                  << 5U)) 
                                                - (IData)(0x001fU))))))))) {
                    VL_SFORMAT_NX(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__105__detail
                                  ,"word=%0d",1, '~',32,__Vtask_tb_sha256_public__DOT__load_block__101__n);
                    vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__105__code = "block_readback"s;
                    VL_WRITEF_NX("SHA_FUNC_FAIL code=%s case=%0d %s\n[%0t] %%Fatal: tb_sha256_public.sv:28: Assertion failed in %m: public-port SHA functional suite failed\n",6, 'M',vlSymsp->name(),"tb_sha256_public.fail", 'T',-9
                                 , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__105__code)
                                 , '~',32,vlSelfRef.tb_sha256_public__DOT__current_case
                                 , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__105__detail)
                                 , '#',64,VL_TIME_UNITED_Q(1000));
                    VL_STOP_MT("/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 28, "", false);
                }
                __Vtask_tb_sha256_public__DOT__load_block__101__n 
                    = ((IData)(1U) + __Vtask_tb_sha256_public__DOT__load_block__101__n);
            }
            __Vtask_tb_sha256_public__DOT__bus_write__106__data 
                = ((0x00000100U == vlSelfRef.tb_sha256_public__DOT__mode)
                    ? 5U : 1U);
            __Vtask_tb_sha256_public__DOT__bus_write__106__a = 8U;
            Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                                    "@(negedge tb_sha256_public.clk)");
            co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                                 nullptr, 
                                                                 "@(negedge tb_sha256_public.clk)", 
                                                                 "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                                 44);
            vlSelfRef.tb_sha256_public__DOT__cs = 1U;
            vlSelfRef.tb_sha256_public__DOT__we = 1U;
            vlSelfRef.tb_sha256_public__DOT__address 
                = __Vtask_tb_sha256_public__DOT__bus_write__106__a;
            vlSelfRef.tb_sha256_public__DOT__write_data 
                = __Vtask_tb_sha256_public__DOT__bus_write__106__data;
            Vtb_sha256_public___024root____VbeforeTrig_h8ad51a32__0(vlSelf, 
                                                                    "@(posedge tb_sha256_public.clk)");
            co_await vlSelfRef.__VtrigSched_h8ad51a32__0.trigger(0U, 
                                                                 nullptr, 
                                                                 "@(posedge tb_sha256_public.clk)", 
                                                                 "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                                 45);
            co_await vlSelfRef.__VdlySched.delay(0x00000000000003e8ULL, 
                                                 nullptr, 
                                                 "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                 45);
            if (VL_UNLIKELY(((0U != vlSelfRef.tb_sha256_public__DOT__dut__DOT__tmp_read_data)))) {
                vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__107__detail = "source_default_must_be_zero"s;
                vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__107__code = "write_read_data"s;
                VL_WRITEF_NX("SHA_FUNC_FAIL code=%s case=%0d %s\n[%0t] %%Fatal: tb_sha256_public.sv:28: Assertion failed in %m: public-port SHA functional suite failed\n",6, 'M',vlSymsp->name(),"tb_sha256_public.fail", 'T',-9
                             , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__107__code)
                             , '~',32,vlSelfRef.tb_sha256_public__DOT__current_case
                             , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__107__detail)
                             , '#',64,VL_TIME_UNITED_Q(1000));
                VL_STOP_MT("/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 28, "", false);
            }
            Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                                    "@(negedge tb_sha256_public.clk)");
            co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                                 nullptr, 
                                                                 "@(negedge tb_sha256_public.clk)", 
                                                                 "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                                 47);
            vlSelfRef.tb_sha256_public__DOT__cs = 0U;
            vlSelfRef.tb_sha256_public__DOT__we = 0U;
            vlSelfRef.tb_sha256_public__DOT__address = 0U;
            vlSelfRef.tb_sha256_public__DOT__write_data = 0U;
            __Vtask_tb_sha256_public__DOT__accepted__108__start = 0;
            __Vtask_tb_sha256_public__DOT__accepted__108__status = 0;
            __Vtask_tb_sha256_public__DOT__accepted__108__start 
                = vlSelfRef.tb_sha256_public__DOT__cycles;
            __Vtask_tb_sha256_public__DOT__accepted__108__status = 1U;
            while ((1U & __Vtask_tb_sha256_public__DOT__accepted__108__status)) {
                if (VL_UNLIKELY((VL_LTES_III(32, 0x00000010U, 
                                             (vlSelfRef.tb_sha256_public__DOT__cycles 
                                              - __Vtask_tb_sha256_public__DOT__accepted__108__start))))) {
                    vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__109__detail = "limit=16"s;
                    vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__109__code = "accept_watchdog"s;
                    VL_WRITEF_NX("SHA_FUNC_FAIL code=%s case=%0d %s\n[%0t] %%Fatal: tb_sha256_public.sv:28: Assertion failed in %m: public-port SHA functional suite failed\n",6, 'M',vlSymsp->name(),"tb_sha256_public.fail", 'T',-9
                                 , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__109__code)
                                 , '~',32,vlSelfRef.tb_sha256_public__DOT__current_case
                                 , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__109__detail)
                                 , '#',64,VL_TIME_UNITED_Q(1000));
                    VL_STOP_MT("/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 28, "", false);
                }
                __Vtask_tb_sha256_public__DOT__bus_read__110__a = 9U;
                __Vtask_tb_sha256_public__DOT__bus_read__110__data = 0;
                Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                                        "@(negedge tb_sha256_public.clk)");
                co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                                     nullptr, 
                                                                     "@(negedge tb_sha256_public.clk)", 
                                                                     "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                                     52);
                vlSelfRef.tb_sha256_public__DOT__cs = 1U;
                vlSelfRef.tb_sha256_public__DOT__we = 0U;
                vlSelfRef.tb_sha256_public__DOT__address 
                    = __Vtask_tb_sha256_public__DOT__bus_read__110__a;
                vlSelfRef.tb_sha256_public__DOT__write_data = 0U;
                Vtb_sha256_public___024root____VbeforeTrig_h8ad51a32__0(vlSelf, 
                                                                        "@(posedge tb_sha256_public.clk)");
                co_await vlSelfRef.__VtrigSched_h8ad51a32__0.trigger(0U, 
                                                                     nullptr, 
                                                                     "@(posedge tb_sha256_public.clk)", 
                                                                     "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                                     53);
                co_await vlSelfRef.__VdlySched.delay(0x00000000000003e8ULL, 
                                                     nullptr, 
                                                     "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                     53);
                __Vtask_tb_sha256_public__DOT__bus_read__110__data 
                    = vlSelfRef.tb_sha256_public__DOT__dut__DOT__tmp_read_data;
                Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                                        "@(negedge tb_sha256_public.clk)");
                co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                                     nullptr, 
                                                                     "@(negedge tb_sha256_public.clk)", 
                                                                     "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                                     55);
                vlSelfRef.tb_sha256_public__DOT__cs = 0U;
                vlSelfRef.tb_sha256_public__DOT__address = 0U;
                __Vtask_tb_sha256_public__DOT__accepted__108__status 
                    = __Vtask_tb_sha256_public__DOT__bus_read__110__data;
            }
            if (VL_UNLIKELY(((2U & __Vtask_tb_sha256_public__DOT__accepted__108__status)))) {
                vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__111__detail = "stale_digest_valid_not_cleared"s;
                vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__111__code = "accept_valid"s;
                VL_WRITEF_NX("SHA_FUNC_FAIL code=%s case=%0d %s\n[%0t] %%Fatal: tb_sha256_public.sv:28: Assertion failed in %m: public-port SHA functional suite failed\n",6, 'M',vlSymsp->name(),"tb_sha256_public.fail", 'T',-9
                             , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__111__code)
                             , '~',32,vlSelfRef.tb_sha256_public__DOT__current_case
                             , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__111__detail)
                             , '#',64,VL_TIME_UNITED_Q(1000));
                VL_STOP_MT("/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 28, "", false);
            }
            if (VL_UNLIKELY(((0U != (__Vtask_tb_sha256_public__DOT__accepted__108__status 
                                     >> 2U))))) {
                vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__112__detail = "nonzero_reserved_bits"s;
                vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__112__code = "status_reserved"s;
                VL_WRITEF_NX("SHA_FUNC_FAIL code=%s case=%0d %s\n[%0t] %%Fatal: tb_sha256_public.sv:28: Assertion failed in %m: public-port SHA functional suite failed\n",6, 'M',vlSymsp->name(),"tb_sha256_public.fail", 'T',-9
                             , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__112__code)
                             , '~',32,vlSelfRef.tb_sha256_public__DOT__current_case
                             , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__112__detail)
                             , '#',64,VL_TIME_UNITED_Q(1000));
                VL_STOP_MT("/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 28, "", false);
            }
            VL_WRITEF_NX("SHA_FUNC_RESET_ABORT case=%0d accepted=1\n",1
                         , '~',32,tb_sha256_public__DOT__i);
            __Vtask_tb_sha256_public__DOT__idle__113__count = 7U;
            __Vtask_tb_sha256_public__DOT__idle__113__n = 0;
            __Vtask_tb_sha256_public__DOT__idle__113__n = 0U;
            while (VL_LTS_III(32, __Vtask_tb_sha256_public__DOT__idle__113__n, __Vtask_tb_sha256_public__DOT__idle__113__count)) {
                Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                                        "@(negedge tb_sha256_public.clk)");
                co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                                     nullptr, 
                                                                     "@(negedge tb_sha256_public.clk)", 
                                                                     "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                                     68);
                vlSelfRef.tb_sha256_public__DOT__cs = 0U;
                vlSelfRef.tb_sha256_public__DOT__we = 0U;
                vlSelfRef.tb_sha256_public__DOT__address = 0U;
                vlSelfRef.tb_sha256_public__DOT__write_data = 0U;
                __Vtask_tb_sha256_public__DOT__idle__113__n 
                    = ((IData)(1U) + __Vtask_tb_sha256_public__DOT__idle__113__n);
            }
            vlSelfRef.__Vtask_tb_sha256_public__DOT__external_reset__114__kind = "mid"s;
            __Vtask_tb_sha256_public__DOT__external_reset__114__tb_sha256_public__DOT__unnamedblk1_1__DOT____Vrepeat0 = 0U;
            __Vtask_tb_sha256_public__DOT__external_reset__114__tb_sha256_public__DOT__unnamedblk1_2__DOT____Vrepeat1 = 0U;
            Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                                    "@(negedge tb_sha256_public.clk)");
            co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                                 nullptr, 
                                                                 "@(negedge tb_sha256_public.clk)", 
                                                                 "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                                 84);
            vlSelfRef.tb_sha256_public__DOT__cs = 1U;
            vlSelfRef.tb_sha256_public__DOT__we = 0U;
            vlSelfRef.tb_sha256_public__DOT__address = 0x20U;
            vlSelfRef.tb_sha256_public__DOT__write_data = 0U;
            vlSelfRef.tb_sha256_public__DOT__reset_n = 0U;
            co_await vlSelfRef.__VdlySched.delay(0x00000000000003e8ULL, 
                                                 nullptr, 
                                                 "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                 85);
            if (VL_UNLIKELY(((0U != vlSelfRef.tb_sha256_public__DOT__dut__DOT__tmp_read_data)))) {
                vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__115__detail = "digest_did_not_clear_off_edge"s;
                vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__115__code = "asynchronous_reset"s;
                VL_WRITEF_NX("SHA_FUNC_FAIL code=%s case=%0d %s\n[%0t] %%Fatal: tb_sha256_public.sv:28: Assertion failed in %m: public-port SHA functional suite failed\n",6, 'M',vlSymsp->name(),"tb_sha256_public.fail", 'T',-9
                             , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__115__code)
                             , '~',32,vlSelfRef.tb_sha256_public__DOT__current_case
                             , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__115__detail)
                             , '#',64,VL_TIME_UNITED_Q(1000));
                VL_STOP_MT("/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 28, "", false);
            }
            vlSelfRef.tb_sha256_public__DOT__cs = 0U;
            vlSelfRef.tb_sha256_public__DOT__address = 0U;
            __Vtask_tb_sha256_public__DOT__external_reset__114__tb_sha256_public__DOT__unnamedblk1_1__DOT____Vrepeat0 = 5U;
            while (VL_LTS_III(32, 0U, __Vtask_tb_sha256_public__DOT__external_reset__114__tb_sha256_public__DOT__unnamedblk1_1__DOT____Vrepeat0)) {
                Vtb_sha256_public___024root____VbeforeTrig_h8ad51a32__0(vlSelf, 
                                                                        "@(posedge tb_sha256_public.clk)");
                co_await vlSelfRef.__VtrigSched_h8ad51a32__0.trigger(0U, 
                                                                     nullptr, 
                                                                     "@(posedge tb_sha256_public.clk)", 
                                                                     "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                                     88);
                __Vtask_tb_sha256_public__DOT__external_reset__114__tb_sha256_public__DOT__unnamedblk1_1__DOT____Vrepeat0 
                    = (__Vtask_tb_sha256_public__DOT__external_reset__114__tb_sha256_public__DOT__unnamedblk1_1__DOT____Vrepeat0 
                       - (IData)(1U));
            }
            Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                                    "@(negedge tb_sha256_public.clk)");
            co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                                 nullptr, 
                                                                 "@(negedge tb_sha256_public.clk)", 
                                                                 "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                                 89);
            vlSelfRef.tb_sha256_public__DOT__reset_n = 1U;
            __Vtask_tb_sha256_public__DOT__external_reset__114__tb_sha256_public__DOT__unnamedblk1_2__DOT____Vrepeat1 = 2U;
            while (VL_LTS_III(32, 0U, __Vtask_tb_sha256_public__DOT__external_reset__114__tb_sha256_public__DOT__unnamedblk1_2__DOT____Vrepeat1)) {
                Vtb_sha256_public___024root____VbeforeTrig_h8ad51a32__0(vlSelf, 
                                                                        "@(posedge tb_sha256_public.clk)");
                co_await vlSelfRef.__VtrigSched_h8ad51a32__0.trigger(0U, 
                                                                     nullptr, 
                                                                     "@(posedge tb_sha256_public.clk)", 
                                                                     "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                                     90);
                __Vtask_tb_sha256_public__DOT__external_reset__114__tb_sha256_public__DOT__unnamedblk1_2__DOT____Vrepeat1 
                    = (__Vtask_tb_sha256_public__DOT__external_reset__114__tb_sha256_public__DOT__unnamedblk1_2__DOT____Vrepeat1 
                       - (IData)(1U));
            }
            co_await vlSelfRef.__VdlySched.delay(0x00000000000003e8ULL, 
                                                 nullptr, 
                                                 "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                 90);
            __Vtask_tb_sha256_public__DOT__check_reset_registers__116__n = 0;
            __Vtask_tb_sha256_public__DOT__check_reset_registers__116__status = 0;
            __Vtask_tb_sha256_public__DOT__expect_read__117__expected = 4U;
            __Vtask_tb_sha256_public__DOT__expect_read__117__a = 8U;
            __Vtask_tb_sha256_public__DOT__expect_read__117__actual = 0;
            __Vtask_tb_sha256_public__DOT__bus_read__118__a 
                = __Vtask_tb_sha256_public__DOT__expect_read__117__a;
            __Vtask_tb_sha256_public__DOT__bus_read__118__data = 0;
            Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                                    "@(negedge tb_sha256_public.clk)");
            co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                                 nullptr, 
                                                                 "@(negedge tb_sha256_public.clk)", 
                                                                 "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                                 52);
            vlSelfRef.tb_sha256_public__DOT__cs = 1U;
            vlSelfRef.tb_sha256_public__DOT__we = 0U;
            vlSelfRef.tb_sha256_public__DOT__address 
                = __Vtask_tb_sha256_public__DOT__bus_read__118__a;
            vlSelfRef.tb_sha256_public__DOT__write_data = 0U;
            Vtb_sha256_public___024root____VbeforeTrig_h8ad51a32__0(vlSelf, 
                                                                    "@(posedge tb_sha256_public.clk)");
            co_await vlSelfRef.__VtrigSched_h8ad51a32__0.trigger(0U, 
                                                                 nullptr, 
                                                                 "@(posedge tb_sha256_public.clk)", 
                                                                 "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                                 53);
            co_await vlSelfRef.__VdlySched.delay(0x00000000000003e8ULL, 
                                                 nullptr, 
                                                 "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                 53);
            __Vtask_tb_sha256_public__DOT__bus_read__118__data 
                = vlSelfRef.tb_sha256_public__DOT__dut__DOT__tmp_read_data;
            Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                                    "@(negedge tb_sha256_public.clk)");
            co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                                 nullptr, 
                                                                 "@(negedge tb_sha256_public.clk)", 
                                                                 "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                                 55);
            vlSelfRef.tb_sha256_public__DOT__cs = 0U;
            vlSelfRef.tb_sha256_public__DOT__address = 0U;
            __Vtask_tb_sha256_public__DOT__expect_read__117__actual 
                = __Vtask_tb_sha256_public__DOT__bus_read__118__data;
            if (VL_UNLIKELY(((__Vtask_tb_sha256_public__DOT__expect_read__117__actual 
                              != __Vtask_tb_sha256_public__DOT__expect_read__117__expected)))) {
                VL_SFORMAT_NX(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__119__detail
                              ,"address=%02x expected=%08x observed=%08x",3
                              , '#',8,__Vtask_tb_sha256_public__DOT__expect_read__117__a
                              , '#',32,__Vtask_tb_sha256_public__DOT__expect_read__117__expected
                              , '#',32,__Vtask_tb_sha256_public__DOT__expect_read__117__actual);
                vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__119__code = "register"s;
                VL_WRITEF_NX("SHA_FUNC_FAIL code=%s case=%0d %s\n[%0t] %%Fatal: tb_sha256_public.sv:28: Assertion failed in %m: public-port SHA functional suite failed\n",6, 'M',vlSymsp->name(),"tb_sha256_public.fail", 'T',-9
                             , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__119__code)
                             , '~',32,vlSelfRef.tb_sha256_public__DOT__current_case
                             , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__119__detail)
                             , '#',64,VL_TIME_UNITED_Q(1000));
                VL_STOP_MT("/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 28, "", false);
            }
            __Vtask_tb_sha256_public__DOT__check_reset_registers__116__n = 0U;
            while (VL_GTS_III(32, 0x00000010U, __Vtask_tb_sha256_public__DOT__check_reset_registers__116__n)) {
                __Vtask_tb_sha256_public__DOT__expect_read__120__expected = 0U;
                __Vtask_tb_sha256_public__DOT__expect_read__120__a 
                    = (0x000000ffU & ((IData)(0x10U) 
                                      + __Vtask_tb_sha256_public__DOT__check_reset_registers__116__n));
                __Vtask_tb_sha256_public__DOT__expect_read__120__actual = 0;
                __Vtask_tb_sha256_public__DOT__bus_read__121__a 
                    = __Vtask_tb_sha256_public__DOT__expect_read__120__a;
                __Vtask_tb_sha256_public__DOT__bus_read__121__data = 0;
                Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                                        "@(negedge tb_sha256_public.clk)");
                co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                                     nullptr, 
                                                                     "@(negedge tb_sha256_public.clk)", 
                                                                     "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                                     52);
                vlSelfRef.tb_sha256_public__DOT__cs = 1U;
                vlSelfRef.tb_sha256_public__DOT__we = 0U;
                vlSelfRef.tb_sha256_public__DOT__address 
                    = __Vtask_tb_sha256_public__DOT__bus_read__121__a;
                vlSelfRef.tb_sha256_public__DOT__write_data = 0U;
                Vtb_sha256_public___024root____VbeforeTrig_h8ad51a32__0(vlSelf, 
                                                                        "@(posedge tb_sha256_public.clk)");
                co_await vlSelfRef.__VtrigSched_h8ad51a32__0.trigger(0U, 
                                                                     nullptr, 
                                                                     "@(posedge tb_sha256_public.clk)", 
                                                                     "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                                     53);
                co_await vlSelfRef.__VdlySched.delay(0x00000000000003e8ULL, 
                                                     nullptr, 
                                                     "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                     53);
                __Vtask_tb_sha256_public__DOT__bus_read__121__data 
                    = vlSelfRef.tb_sha256_public__DOT__dut__DOT__tmp_read_data;
                Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                                        "@(negedge tb_sha256_public.clk)");
                co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                                     nullptr, 
                                                                     "@(negedge tb_sha256_public.clk)", 
                                                                     "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                                     55);
                vlSelfRef.tb_sha256_public__DOT__cs = 0U;
                vlSelfRef.tb_sha256_public__DOT__address = 0U;
                __Vtask_tb_sha256_public__DOT__expect_read__120__actual 
                    = __Vtask_tb_sha256_public__DOT__bus_read__121__data;
                if (VL_UNLIKELY(((__Vtask_tb_sha256_public__DOT__expect_read__120__actual 
                                  != __Vtask_tb_sha256_public__DOT__expect_read__120__expected)))) {
                    VL_SFORMAT_NX(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__122__detail
                                  ,"address=%02x expected=%08x observed=%08x",3
                                  , '#',8,__Vtask_tb_sha256_public__DOT__expect_read__120__a
                                  , '#',32,__Vtask_tb_sha256_public__DOT__expect_read__120__expected
                                  , '#',32,__Vtask_tb_sha256_public__DOT__expect_read__120__actual);
                    vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__122__code = "register"s;
                    VL_WRITEF_NX("SHA_FUNC_FAIL code=%s case=%0d %s\n[%0t] %%Fatal: tb_sha256_public.sv:28: Assertion failed in %m: public-port SHA functional suite failed\n",6, 'M',vlSymsp->name(),"tb_sha256_public.fail", 'T',-9
                                 , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__122__code)
                                 , '~',32,vlSelfRef.tb_sha256_public__DOT__current_case
                                 , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__122__detail)
                                 , '#',64,VL_TIME_UNITED_Q(1000));
                    VL_STOP_MT("/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 28, "", false);
                }
                __Vtask_tb_sha256_public__DOT__check_reset_registers__116__n 
                    = ((IData)(1U) + __Vtask_tb_sha256_public__DOT__check_reset_registers__116__n);
            }
            __Vtask_tb_sha256_public__DOT__check_reset_registers__116__n = 0U;
            while (VL_GTS_III(32, 8U, __Vtask_tb_sha256_public__DOT__check_reset_registers__116__n)) {
                __Vtask_tb_sha256_public__DOT__expect_read__123__expected = 0U;
                __Vtask_tb_sha256_public__DOT__expect_read__123__a 
                    = (0x000000ffU & ((IData)(0x20U) 
                                      + __Vtask_tb_sha256_public__DOT__check_reset_registers__116__n));
                __Vtask_tb_sha256_public__DOT__expect_read__123__actual = 0;
                __Vtask_tb_sha256_public__DOT__bus_read__124__a 
                    = __Vtask_tb_sha256_public__DOT__expect_read__123__a;
                __Vtask_tb_sha256_public__DOT__bus_read__124__data = 0;
                Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                                        "@(negedge tb_sha256_public.clk)");
                co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                                     nullptr, 
                                                                     "@(negedge tb_sha256_public.clk)", 
                                                                     "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                                     52);
                vlSelfRef.tb_sha256_public__DOT__cs = 1U;
                vlSelfRef.tb_sha256_public__DOT__we = 0U;
                vlSelfRef.tb_sha256_public__DOT__address 
                    = __Vtask_tb_sha256_public__DOT__bus_read__124__a;
                vlSelfRef.tb_sha256_public__DOT__write_data = 0U;
                Vtb_sha256_public___024root____VbeforeTrig_h8ad51a32__0(vlSelf, 
                                                                        "@(posedge tb_sha256_public.clk)");
                co_await vlSelfRef.__VtrigSched_h8ad51a32__0.trigger(0U, 
                                                                     nullptr, 
                                                                     "@(posedge tb_sha256_public.clk)", 
                                                                     "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                                     53);
                co_await vlSelfRef.__VdlySched.delay(0x00000000000003e8ULL, 
                                                     nullptr, 
                                                     "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                     53);
                __Vtask_tb_sha256_public__DOT__bus_read__124__data 
                    = vlSelfRef.tb_sha256_public__DOT__dut__DOT__tmp_read_data;
                Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                                        "@(negedge tb_sha256_public.clk)");
                co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                                     nullptr, 
                                                                     "@(negedge tb_sha256_public.clk)", 
                                                                     "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                                     55);
                vlSelfRef.tb_sha256_public__DOT__cs = 0U;
                vlSelfRef.tb_sha256_public__DOT__address = 0U;
                __Vtask_tb_sha256_public__DOT__expect_read__123__actual 
                    = __Vtask_tb_sha256_public__DOT__bus_read__124__data;
                if (VL_UNLIKELY(((__Vtask_tb_sha256_public__DOT__expect_read__123__actual 
                                  != __Vtask_tb_sha256_public__DOT__expect_read__123__expected)))) {
                    VL_SFORMAT_NX(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__125__detail
                                  ,"address=%02x expected=%08x observed=%08x",3
                                  , '#',8,__Vtask_tb_sha256_public__DOT__expect_read__123__a
                                  , '#',32,__Vtask_tb_sha256_public__DOT__expect_read__123__expected
                                  , '#',32,__Vtask_tb_sha256_public__DOT__expect_read__123__actual);
                    vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__125__code = "register"s;
                    VL_WRITEF_NX("SHA_FUNC_FAIL code=%s case=%0d %s\n[%0t] %%Fatal: tb_sha256_public.sv:28: Assertion failed in %m: public-port SHA functional suite failed\n",6, 'M',vlSymsp->name(),"tb_sha256_public.fail", 'T',-9
                                 , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__125__code)
                                 , '~',32,vlSelfRef.tb_sha256_public__DOT__current_case
                                 , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__125__detail)
                                 , '#',64,VL_TIME_UNITED_Q(1000));
                    VL_STOP_MT("/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 28, "", false);
                }
                __Vtask_tb_sha256_public__DOT__check_reset_registers__116__n 
                    = ((IData)(1U) + __Vtask_tb_sha256_public__DOT__check_reset_registers__116__n);
            }
            __Vtask_tb_sha256_public__DOT__bus_read__126__a = 9U;
            __Vtask_tb_sha256_public__DOT__bus_read__126__data = 0;
            Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                                    "@(negedge tb_sha256_public.clk)");
            co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                                 nullptr, 
                                                                 "@(negedge tb_sha256_public.clk)", 
                                                                 "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                                 52);
            vlSelfRef.tb_sha256_public__DOT__cs = 1U;
            vlSelfRef.tb_sha256_public__DOT__we = 0U;
            vlSelfRef.tb_sha256_public__DOT__address 
                = __Vtask_tb_sha256_public__DOT__bus_read__126__a;
            vlSelfRef.tb_sha256_public__DOT__write_data = 0U;
            Vtb_sha256_public___024root____VbeforeTrig_h8ad51a32__0(vlSelf, 
                                                                    "@(posedge tb_sha256_public.clk)");
            co_await vlSelfRef.__VtrigSched_h8ad51a32__0.trigger(0U, 
                                                                 nullptr, 
                                                                 "@(posedge tb_sha256_public.clk)", 
                                                                 "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                                 53);
            co_await vlSelfRef.__VdlySched.delay(0x00000000000003e8ULL, 
                                                 nullptr, 
                                                 "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                 53);
            __Vtask_tb_sha256_public__DOT__bus_read__126__data 
                = vlSelfRef.tb_sha256_public__DOT__dut__DOT__tmp_read_data;
            Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                                    "@(negedge tb_sha256_public.clk)");
            co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                                 nullptr, 
                                                                 "@(negedge tb_sha256_public.clk)", 
                                                                 "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                                 55);
            vlSelfRef.tb_sha256_public__DOT__cs = 0U;
            vlSelfRef.tb_sha256_public__DOT__address = 0U;
            __Vtask_tb_sha256_public__DOT__check_reset_registers__116__status 
                = __Vtask_tb_sha256_public__DOT__bus_read__126__data;
            if (VL_UNLIKELY(((1U != __Vtask_tb_sha256_public__DOT__check_reset_registers__116__status)))) {
                VL_SFORMAT_NX(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__127__detail
                              ,"observed=%08x",1, '#',32,__Vtask_tb_sha256_public__DOT__check_reset_registers__116__status);
                vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__127__code = "reset_status"s;
                VL_WRITEF_NX("SHA_FUNC_FAIL code=%s case=%0d %s\n[%0t] %%Fatal: tb_sha256_public.sv:28: Assertion failed in %m: public-port SHA functional suite failed\n",6, 'M',vlSymsp->name(),"tb_sha256_public.fail", 'T',-9
                             , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__127__code)
                             , '~',32,vlSelfRef.tb_sha256_public__DOT__current_case
                             , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__127__detail)
                             , '#',64,VL_TIME_UNITED_Q(1000));
                VL_STOP_MT("/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 28, "", false);
            }
            VL_WRITEF_NX("SHA_FUNC_RESET kind=%s\n",1
                         , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__external_reset__114__kind));
            vlSelfRef.__Vtask_tb_sha256_public__DOT__protocol__128__name = "reset_mid"s;
            vlSelfRef.tb_sha256_public__DOT__protocol_count 
                = ((IData)(1U) + vlSelfRef.tb_sha256_public__DOT__protocol_count);
            VL_WRITEF_NX("SHA_FUNC_PROTOCOL name=%s\n",1
                         , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__protocol__128__name));
        } else if (VL_UNLIKELY(((3U == vlSelfRef.tb_sha256_public__DOT__reset_kind)))) {
            vlSelfRef.__Vtask_tb_sha256_public__DOT__external_reset__129__kind = "after"s;
            __Vtask_tb_sha256_public__DOT__external_reset__129__tb_sha256_public__DOT__unnamedblk1_1__DOT____Vrepeat0 = 0U;
            __Vtask_tb_sha256_public__DOT__external_reset__129__tb_sha256_public__DOT__unnamedblk1_2__DOT____Vrepeat1 = 0U;
            Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                                    "@(negedge tb_sha256_public.clk)");
            co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                                 nullptr, 
                                                                 "@(negedge tb_sha256_public.clk)", 
                                                                 "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                                 84);
            vlSelfRef.tb_sha256_public__DOT__cs = 1U;
            vlSelfRef.tb_sha256_public__DOT__we = 0U;
            vlSelfRef.tb_sha256_public__DOT__address = 0x20U;
            vlSelfRef.tb_sha256_public__DOT__write_data = 0U;
            vlSelfRef.tb_sha256_public__DOT__reset_n = 0U;
            co_await vlSelfRef.__VdlySched.delay(0x00000000000003e8ULL, 
                                                 nullptr, 
                                                 "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                 85);
            if (VL_UNLIKELY(((0U != vlSelfRef.tb_sha256_public__DOT__dut__DOT__tmp_read_data)))) {
                vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__130__detail = "digest_did_not_clear_off_edge"s;
                vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__130__code = "asynchronous_reset"s;
                VL_WRITEF_NX("SHA_FUNC_FAIL code=%s case=%0d %s\n[%0t] %%Fatal: tb_sha256_public.sv:28: Assertion failed in %m: public-port SHA functional suite failed\n",6, 'M',vlSymsp->name(),"tb_sha256_public.fail", 'T',-9
                             , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__130__code)
                             , '~',32,vlSelfRef.tb_sha256_public__DOT__current_case
                             , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__130__detail)
                             , '#',64,VL_TIME_UNITED_Q(1000));
                VL_STOP_MT("/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 28, "", false);
            }
            vlSelfRef.tb_sha256_public__DOT__cs = 0U;
            vlSelfRef.tb_sha256_public__DOT__address = 0U;
            __Vtask_tb_sha256_public__DOT__external_reset__129__tb_sha256_public__DOT__unnamedblk1_1__DOT____Vrepeat0 = 5U;
            while (VL_LTS_III(32, 0U, __Vtask_tb_sha256_public__DOT__external_reset__129__tb_sha256_public__DOT__unnamedblk1_1__DOT____Vrepeat0)) {
                Vtb_sha256_public___024root____VbeforeTrig_h8ad51a32__0(vlSelf, 
                                                                        "@(posedge tb_sha256_public.clk)");
                co_await vlSelfRef.__VtrigSched_h8ad51a32__0.trigger(0U, 
                                                                     nullptr, 
                                                                     "@(posedge tb_sha256_public.clk)", 
                                                                     "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                                     88);
                __Vtask_tb_sha256_public__DOT__external_reset__129__tb_sha256_public__DOT__unnamedblk1_1__DOT____Vrepeat0 
                    = (__Vtask_tb_sha256_public__DOT__external_reset__129__tb_sha256_public__DOT__unnamedblk1_1__DOT____Vrepeat0 
                       - (IData)(1U));
            }
            Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                                    "@(negedge tb_sha256_public.clk)");
            co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                                 nullptr, 
                                                                 "@(negedge tb_sha256_public.clk)", 
                                                                 "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                                 89);
            vlSelfRef.tb_sha256_public__DOT__reset_n = 1U;
            __Vtask_tb_sha256_public__DOT__external_reset__129__tb_sha256_public__DOT__unnamedblk1_2__DOT____Vrepeat1 = 2U;
            while (VL_LTS_III(32, 0U, __Vtask_tb_sha256_public__DOT__external_reset__129__tb_sha256_public__DOT__unnamedblk1_2__DOT____Vrepeat1)) {
                Vtb_sha256_public___024root____VbeforeTrig_h8ad51a32__0(vlSelf, 
                                                                        "@(posedge tb_sha256_public.clk)");
                co_await vlSelfRef.__VtrigSched_h8ad51a32__0.trigger(0U, 
                                                                     nullptr, 
                                                                     "@(posedge tb_sha256_public.clk)", 
                                                                     "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                                     90);
                __Vtask_tb_sha256_public__DOT__external_reset__129__tb_sha256_public__DOT__unnamedblk1_2__DOT____Vrepeat1 
                    = (__Vtask_tb_sha256_public__DOT__external_reset__129__tb_sha256_public__DOT__unnamedblk1_2__DOT____Vrepeat1 
                       - (IData)(1U));
            }
            co_await vlSelfRef.__VdlySched.delay(0x00000000000003e8ULL, 
                                                 nullptr, 
                                                 "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                 90);
            __Vtask_tb_sha256_public__DOT__check_reset_registers__131__n = 0;
            __Vtask_tb_sha256_public__DOT__check_reset_registers__131__status = 0;
            __Vtask_tb_sha256_public__DOT__expect_read__132__expected = 4U;
            __Vtask_tb_sha256_public__DOT__expect_read__132__a = 8U;
            __Vtask_tb_sha256_public__DOT__expect_read__132__actual = 0;
            __Vtask_tb_sha256_public__DOT__bus_read__133__a 
                = __Vtask_tb_sha256_public__DOT__expect_read__132__a;
            __Vtask_tb_sha256_public__DOT__bus_read__133__data = 0;
            Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                                    "@(negedge tb_sha256_public.clk)");
            co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                                 nullptr, 
                                                                 "@(negedge tb_sha256_public.clk)", 
                                                                 "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                                 52);
            vlSelfRef.tb_sha256_public__DOT__cs = 1U;
            vlSelfRef.tb_sha256_public__DOT__we = 0U;
            vlSelfRef.tb_sha256_public__DOT__address 
                = __Vtask_tb_sha256_public__DOT__bus_read__133__a;
            vlSelfRef.tb_sha256_public__DOT__write_data = 0U;
            Vtb_sha256_public___024root____VbeforeTrig_h8ad51a32__0(vlSelf, 
                                                                    "@(posedge tb_sha256_public.clk)");
            co_await vlSelfRef.__VtrigSched_h8ad51a32__0.trigger(0U, 
                                                                 nullptr, 
                                                                 "@(posedge tb_sha256_public.clk)", 
                                                                 "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                                 53);
            co_await vlSelfRef.__VdlySched.delay(0x00000000000003e8ULL, 
                                                 nullptr, 
                                                 "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                 53);
            __Vtask_tb_sha256_public__DOT__bus_read__133__data 
                = vlSelfRef.tb_sha256_public__DOT__dut__DOT__tmp_read_data;
            Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                                    "@(negedge tb_sha256_public.clk)");
            co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                                 nullptr, 
                                                                 "@(negedge tb_sha256_public.clk)", 
                                                                 "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                                 55);
            vlSelfRef.tb_sha256_public__DOT__cs = 0U;
            vlSelfRef.tb_sha256_public__DOT__address = 0U;
            __Vtask_tb_sha256_public__DOT__expect_read__132__actual 
                = __Vtask_tb_sha256_public__DOT__bus_read__133__data;
            if (VL_UNLIKELY(((__Vtask_tb_sha256_public__DOT__expect_read__132__actual 
                              != __Vtask_tb_sha256_public__DOT__expect_read__132__expected)))) {
                VL_SFORMAT_NX(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__134__detail
                              ,"address=%02x expected=%08x observed=%08x",3
                              , '#',8,__Vtask_tb_sha256_public__DOT__expect_read__132__a
                              , '#',32,__Vtask_tb_sha256_public__DOT__expect_read__132__expected
                              , '#',32,__Vtask_tb_sha256_public__DOT__expect_read__132__actual);
                vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__134__code = "register"s;
                VL_WRITEF_NX("SHA_FUNC_FAIL code=%s case=%0d %s\n[%0t] %%Fatal: tb_sha256_public.sv:28: Assertion failed in %m: public-port SHA functional suite failed\n",6, 'M',vlSymsp->name(),"tb_sha256_public.fail", 'T',-9
                             , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__134__code)
                             , '~',32,vlSelfRef.tb_sha256_public__DOT__current_case
                             , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__134__detail)
                             , '#',64,VL_TIME_UNITED_Q(1000));
                VL_STOP_MT("/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 28, "", false);
            }
            __Vtask_tb_sha256_public__DOT__check_reset_registers__131__n = 0U;
            while (VL_GTS_III(32, 0x00000010U, __Vtask_tb_sha256_public__DOT__check_reset_registers__131__n)) {
                __Vtask_tb_sha256_public__DOT__expect_read__135__expected = 0U;
                __Vtask_tb_sha256_public__DOT__expect_read__135__a 
                    = (0x000000ffU & ((IData)(0x10U) 
                                      + __Vtask_tb_sha256_public__DOT__check_reset_registers__131__n));
                __Vtask_tb_sha256_public__DOT__expect_read__135__actual = 0;
                __Vtask_tb_sha256_public__DOT__bus_read__136__a 
                    = __Vtask_tb_sha256_public__DOT__expect_read__135__a;
                __Vtask_tb_sha256_public__DOT__bus_read__136__data = 0;
                Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                                        "@(negedge tb_sha256_public.clk)");
                co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                                     nullptr, 
                                                                     "@(negedge tb_sha256_public.clk)", 
                                                                     "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                                     52);
                vlSelfRef.tb_sha256_public__DOT__cs = 1U;
                vlSelfRef.tb_sha256_public__DOT__we = 0U;
                vlSelfRef.tb_sha256_public__DOT__address 
                    = __Vtask_tb_sha256_public__DOT__bus_read__136__a;
                vlSelfRef.tb_sha256_public__DOT__write_data = 0U;
                Vtb_sha256_public___024root____VbeforeTrig_h8ad51a32__0(vlSelf, 
                                                                        "@(posedge tb_sha256_public.clk)");
                co_await vlSelfRef.__VtrigSched_h8ad51a32__0.trigger(0U, 
                                                                     nullptr, 
                                                                     "@(posedge tb_sha256_public.clk)", 
                                                                     "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                                     53);
                co_await vlSelfRef.__VdlySched.delay(0x00000000000003e8ULL, 
                                                     nullptr, 
                                                     "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                     53);
                __Vtask_tb_sha256_public__DOT__bus_read__136__data 
                    = vlSelfRef.tb_sha256_public__DOT__dut__DOT__tmp_read_data;
                Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                                        "@(negedge tb_sha256_public.clk)");
                co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                                     nullptr, 
                                                                     "@(negedge tb_sha256_public.clk)", 
                                                                     "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                                     55);
                vlSelfRef.tb_sha256_public__DOT__cs = 0U;
                vlSelfRef.tb_sha256_public__DOT__address = 0U;
                __Vtask_tb_sha256_public__DOT__expect_read__135__actual 
                    = __Vtask_tb_sha256_public__DOT__bus_read__136__data;
                if (VL_UNLIKELY(((__Vtask_tb_sha256_public__DOT__expect_read__135__actual 
                                  != __Vtask_tb_sha256_public__DOT__expect_read__135__expected)))) {
                    VL_SFORMAT_NX(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__137__detail
                                  ,"address=%02x expected=%08x observed=%08x",3
                                  , '#',8,__Vtask_tb_sha256_public__DOT__expect_read__135__a
                                  , '#',32,__Vtask_tb_sha256_public__DOT__expect_read__135__expected
                                  , '#',32,__Vtask_tb_sha256_public__DOT__expect_read__135__actual);
                    vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__137__code = "register"s;
                    VL_WRITEF_NX("SHA_FUNC_FAIL code=%s case=%0d %s\n[%0t] %%Fatal: tb_sha256_public.sv:28: Assertion failed in %m: public-port SHA functional suite failed\n",6, 'M',vlSymsp->name(),"tb_sha256_public.fail", 'T',-9
                                 , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__137__code)
                                 , '~',32,vlSelfRef.tb_sha256_public__DOT__current_case
                                 , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__137__detail)
                                 , '#',64,VL_TIME_UNITED_Q(1000));
                    VL_STOP_MT("/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 28, "", false);
                }
                __Vtask_tb_sha256_public__DOT__check_reset_registers__131__n 
                    = ((IData)(1U) + __Vtask_tb_sha256_public__DOT__check_reset_registers__131__n);
            }
            __Vtask_tb_sha256_public__DOT__check_reset_registers__131__n = 0U;
            while (VL_GTS_III(32, 8U, __Vtask_tb_sha256_public__DOT__check_reset_registers__131__n)) {
                __Vtask_tb_sha256_public__DOT__expect_read__138__expected = 0U;
                __Vtask_tb_sha256_public__DOT__expect_read__138__a 
                    = (0x000000ffU & ((IData)(0x20U) 
                                      + __Vtask_tb_sha256_public__DOT__check_reset_registers__131__n));
                __Vtask_tb_sha256_public__DOT__expect_read__138__actual = 0;
                __Vtask_tb_sha256_public__DOT__bus_read__139__a 
                    = __Vtask_tb_sha256_public__DOT__expect_read__138__a;
                __Vtask_tb_sha256_public__DOT__bus_read__139__data = 0;
                Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                                        "@(negedge tb_sha256_public.clk)");
                co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                                     nullptr, 
                                                                     "@(negedge tb_sha256_public.clk)", 
                                                                     "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                                     52);
                vlSelfRef.tb_sha256_public__DOT__cs = 1U;
                vlSelfRef.tb_sha256_public__DOT__we = 0U;
                vlSelfRef.tb_sha256_public__DOT__address 
                    = __Vtask_tb_sha256_public__DOT__bus_read__139__a;
                vlSelfRef.tb_sha256_public__DOT__write_data = 0U;
                Vtb_sha256_public___024root____VbeforeTrig_h8ad51a32__0(vlSelf, 
                                                                        "@(posedge tb_sha256_public.clk)");
                co_await vlSelfRef.__VtrigSched_h8ad51a32__0.trigger(0U, 
                                                                     nullptr, 
                                                                     "@(posedge tb_sha256_public.clk)", 
                                                                     "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                                     53);
                co_await vlSelfRef.__VdlySched.delay(0x00000000000003e8ULL, 
                                                     nullptr, 
                                                     "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                     53);
                __Vtask_tb_sha256_public__DOT__bus_read__139__data 
                    = vlSelfRef.tb_sha256_public__DOT__dut__DOT__tmp_read_data;
                Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                                        "@(negedge tb_sha256_public.clk)");
                co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                                     nullptr, 
                                                                     "@(negedge tb_sha256_public.clk)", 
                                                                     "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                                     55);
                vlSelfRef.tb_sha256_public__DOT__cs = 0U;
                vlSelfRef.tb_sha256_public__DOT__address = 0U;
                __Vtask_tb_sha256_public__DOT__expect_read__138__actual 
                    = __Vtask_tb_sha256_public__DOT__bus_read__139__data;
                if (VL_UNLIKELY(((__Vtask_tb_sha256_public__DOT__expect_read__138__actual 
                                  != __Vtask_tb_sha256_public__DOT__expect_read__138__expected)))) {
                    VL_SFORMAT_NX(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__140__detail
                                  ,"address=%02x expected=%08x observed=%08x",3
                                  , '#',8,__Vtask_tb_sha256_public__DOT__expect_read__138__a
                                  , '#',32,__Vtask_tb_sha256_public__DOT__expect_read__138__expected
                                  , '#',32,__Vtask_tb_sha256_public__DOT__expect_read__138__actual);
                    vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__140__code = "register"s;
                    VL_WRITEF_NX("SHA_FUNC_FAIL code=%s case=%0d %s\n[%0t] %%Fatal: tb_sha256_public.sv:28: Assertion failed in %m: public-port SHA functional suite failed\n",6, 'M',vlSymsp->name(),"tb_sha256_public.fail", 'T',-9
                                 , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__140__code)
                                 , '~',32,vlSelfRef.tb_sha256_public__DOT__current_case
                                 , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__140__detail)
                                 , '#',64,VL_TIME_UNITED_Q(1000));
                    VL_STOP_MT("/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 28, "", false);
                }
                __Vtask_tb_sha256_public__DOT__check_reset_registers__131__n 
                    = ((IData)(1U) + __Vtask_tb_sha256_public__DOT__check_reset_registers__131__n);
            }
            __Vtask_tb_sha256_public__DOT__bus_read__141__a = 9U;
            __Vtask_tb_sha256_public__DOT__bus_read__141__data = 0;
            Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                                    "@(negedge tb_sha256_public.clk)");
            co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                                 nullptr, 
                                                                 "@(negedge tb_sha256_public.clk)", 
                                                                 "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                                 52);
            vlSelfRef.tb_sha256_public__DOT__cs = 1U;
            vlSelfRef.tb_sha256_public__DOT__we = 0U;
            vlSelfRef.tb_sha256_public__DOT__address 
                = __Vtask_tb_sha256_public__DOT__bus_read__141__a;
            vlSelfRef.tb_sha256_public__DOT__write_data = 0U;
            Vtb_sha256_public___024root____VbeforeTrig_h8ad51a32__0(vlSelf, 
                                                                    "@(posedge tb_sha256_public.clk)");
            co_await vlSelfRef.__VtrigSched_h8ad51a32__0.trigger(0U, 
                                                                 nullptr, 
                                                                 "@(posedge tb_sha256_public.clk)", 
                                                                 "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                                 53);
            co_await vlSelfRef.__VdlySched.delay(0x00000000000003e8ULL, 
                                                 nullptr, 
                                                 "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                 53);
            __Vtask_tb_sha256_public__DOT__bus_read__141__data 
                = vlSelfRef.tb_sha256_public__DOT__dut__DOT__tmp_read_data;
            Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                                    "@(negedge tb_sha256_public.clk)");
            co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                                 nullptr, 
                                                                 "@(negedge tb_sha256_public.clk)", 
                                                                 "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                                 55);
            vlSelfRef.tb_sha256_public__DOT__cs = 0U;
            vlSelfRef.tb_sha256_public__DOT__address = 0U;
            __Vtask_tb_sha256_public__DOT__check_reset_registers__131__status 
                = __Vtask_tb_sha256_public__DOT__bus_read__141__data;
            if (VL_UNLIKELY(((1U != __Vtask_tb_sha256_public__DOT__check_reset_registers__131__status)))) {
                VL_SFORMAT_NX(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__142__detail
                              ,"observed=%08x",1, '#',32,__Vtask_tb_sha256_public__DOT__check_reset_registers__131__status);
                vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__142__code = "reset_status"s;
                VL_WRITEF_NX("SHA_FUNC_FAIL code=%s case=%0d %s\n[%0t] %%Fatal: tb_sha256_public.sv:28: Assertion failed in %m: public-port SHA functional suite failed\n",6, 'M',vlSymsp->name(),"tb_sha256_public.fail", 'T',-9
                             , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__142__code)
                             , '~',32,vlSelfRef.tb_sha256_public__DOT__current_case
                             , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__142__detail)
                             , '#',64,VL_TIME_UNITED_Q(1000));
                VL_STOP_MT("/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 28, "", false);
            }
            VL_WRITEF_NX("SHA_FUNC_RESET kind=%s\n",1
                         , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__external_reset__129__kind));
            vlSelfRef.__Vtask_tb_sha256_public__DOT__protocol__143__name = "reset_after"s;
            vlSelfRef.tb_sha256_public__DOT__protocol_count 
                = ((IData)(1U) + vlSelfRef.tb_sha256_public__DOT__protocol_count);
            VL_WRITEF_NX("SHA_FUNC_PROTOCOL name=%s\n",1
                         , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__protocol__143__name));
        } else if (VL_UNLIKELY(((0U != vlSelfRef.tb_sha256_public__DOT__reset_kind)))) {
            vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__144__detail = "unknown_reset_kind"s;
            vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__144__code = "vectors"s;
            VL_WRITEF_NX("SHA_FUNC_FAIL code=%s case=%0d %s\n[%0t] %%Fatal: tb_sha256_public.sv:28: Assertion failed in %m: public-port SHA functional suite failed\n",6, 'M',vlSymsp->name(),"tb_sha256_public.fail", 'T',-9
                         , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__144__code)
                         , '~',32,vlSelfRef.tb_sha256_public__DOT__current_case
                         , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__144__detail)
                         , '#',64,VL_TIME_UNITED_Q(1000));
            VL_STOP_MT("/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 28, "", false);
        }
        vlSelfRef.tb_sha256_public__DOT__j = 0U;
        while (VL_LTS_III(32, vlSelfRef.tb_sha256_public__DOT__j, vlSelfRef.tb_sha256_public__DOT__block_count)) {
            __Vtask_tb_sha256_public__DOT__idle__145__n = 0;
            __Vtask_tb_sha256_public__DOT__idle__145__n = 0U;
            __Vtask_tb_sha256_public__DOT__idle__145__count 
                = ((0x10U >= (0x0000001fU & vlSelfRef.tb_sha256_public__DOT__j))
                    ? vlSelfRef.tb_sha256_public__DOT__gaps
                   [(0x0000001fU & vlSelfRef.tb_sha256_public__DOT__j)]
                    : 0U);
            while (VL_LTS_III(32, __Vtask_tb_sha256_public__DOT__idle__145__n, __Vtask_tb_sha256_public__DOT__idle__145__count)) {
                Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                                        "@(negedge tb_sha256_public.clk)");
                co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                                     nullptr, 
                                                                     "@(negedge tb_sha256_public.clk)", 
                                                                     "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                                     68);
                vlSelfRef.tb_sha256_public__DOT__cs = 0U;
                vlSelfRef.tb_sha256_public__DOT__we = 0U;
                vlSelfRef.tb_sha256_public__DOT__address = 0U;
                vlSelfRef.tb_sha256_public__DOT__write_data = 0U;
                __Vtask_tb_sha256_public__DOT__idle__145__n 
                    = ((IData)(1U) + __Vtask_tb_sha256_public__DOT__idle__145__n);
            }
            if ((0x10U >= (0x0000001fU & vlSelfRef.tb_sha256_public__DOT__j))) {
                __Vtask_tb_sha256_public__DOT__load_block__146__block_value[0U] 
                    = vlSelfRef.tb_sha256_public__DOT__blocks
                    [(0x0000001fU & vlSelfRef.tb_sha256_public__DOT__j)][0U];
                __Vtask_tb_sha256_public__DOT__load_block__146__block_value[1U] 
                    = vlSelfRef.tb_sha256_public__DOT__blocks
                    [(0x0000001fU & vlSelfRef.tb_sha256_public__DOT__j)][1U];
                __Vtask_tb_sha256_public__DOT__load_block__146__block_value[2U] 
                    = vlSelfRef.tb_sha256_public__DOT__blocks
                    [(0x0000001fU & vlSelfRef.tb_sha256_public__DOT__j)][2U];
                __Vtask_tb_sha256_public__DOT__load_block__146__block_value[3U] 
                    = vlSelfRef.tb_sha256_public__DOT__blocks
                    [(0x0000001fU & vlSelfRef.tb_sha256_public__DOT__j)][3U];
                __Vtask_tb_sha256_public__DOT__load_block__146__block_value[4U] 
                    = vlSelfRef.tb_sha256_public__DOT__blocks
                    [(0x0000001fU & vlSelfRef.tb_sha256_public__DOT__j)][4U];
                __Vtask_tb_sha256_public__DOT__load_block__146__block_value[5U] 
                    = vlSelfRef.tb_sha256_public__DOT__blocks
                    [(0x0000001fU & vlSelfRef.tb_sha256_public__DOT__j)][5U];
                __Vtask_tb_sha256_public__DOT__load_block__146__block_value[6U] 
                    = vlSelfRef.tb_sha256_public__DOT__blocks
                    [(0x0000001fU & vlSelfRef.tb_sha256_public__DOT__j)][6U];
                __Vtask_tb_sha256_public__DOT__load_block__146__block_value[7U] 
                    = vlSelfRef.tb_sha256_public__DOT__blocks
                    [(0x0000001fU & vlSelfRef.tb_sha256_public__DOT__j)][7U];
                __Vtask_tb_sha256_public__DOT__load_block__146__block_value[8U] 
                    = vlSelfRef.tb_sha256_public__DOT__blocks
                    [(0x0000001fU & vlSelfRef.tb_sha256_public__DOT__j)][8U];
                __Vtask_tb_sha256_public__DOT__load_block__146__block_value[9U] 
                    = vlSelfRef.tb_sha256_public__DOT__blocks
                    [(0x0000001fU & vlSelfRef.tb_sha256_public__DOT__j)][9U];
                __Vtask_tb_sha256_public__DOT__load_block__146__block_value[10U] 
                    = vlSelfRef.tb_sha256_public__DOT__blocks
                    [(0x0000001fU & vlSelfRef.tb_sha256_public__DOT__j)][10U];
                __Vtask_tb_sha256_public__DOT__load_block__146__block_value[11U] 
                    = vlSelfRef.tb_sha256_public__DOT__blocks
                    [(0x0000001fU & vlSelfRef.tb_sha256_public__DOT__j)][11U];
                __Vtask_tb_sha256_public__DOT__load_block__146__block_value[12U] 
                    = vlSelfRef.tb_sha256_public__DOT__blocks
                    [(0x0000001fU & vlSelfRef.tb_sha256_public__DOT__j)][12U];
                __Vtask_tb_sha256_public__DOT__load_block__146__block_value[13U] 
                    = vlSelfRef.tb_sha256_public__DOT__blocks
                    [(0x0000001fU & vlSelfRef.tb_sha256_public__DOT__j)][13U];
                __Vtask_tb_sha256_public__DOT__load_block__146__block_value[14U] 
                    = vlSelfRef.tb_sha256_public__DOT__blocks
                    [(0x0000001fU & vlSelfRef.tb_sha256_public__DOT__j)][14U];
                __Vtask_tb_sha256_public__DOT__load_block__146__block_value[15U] 
                    = vlSelfRef.tb_sha256_public__DOT__blocks
                    [(0x0000001fU & vlSelfRef.tb_sha256_public__DOT__j)][15U];
            } else {
                VL_ASSIGN_W(512, __Vtask_tb_sha256_public__DOT__load_block__146__block_value, Vtb_sha256_public__ConstPool__CONST_h93e1b771_0);
            }
            __Vtask_tb_sha256_public__DOT__load_block__146__n = 0;
            __Vtask_tb_sha256_public__DOT__load_block__146__word_value = 0;
            __Vtask_tb_sha256_public__DOT__load_block__146__n = 0U;
            while (VL_GTS_III(32, 0x00000010U, __Vtask_tb_sha256_public__DOT__load_block__146__n)) {
                __Vtask_tb_sha256_public__DOT__bus_write__147__data 
                    = (((0U == (0x0000001fU & (((IData)(0x01ffU) 
                                                - (__Vtask_tb_sha256_public__DOT__load_block__146__n 
                                                   << 5U)) 
                                               - (IData)(0x001fU))))
                         ? 0U : (__Vtask_tb_sha256_public__DOT__load_block__146__block_value
                                 [(((IData)(0x0000001fU) 
                                    + (0x000001ffU 
                                       & (((IData)(0x01ffU) 
                                           - (__Vtask_tb_sha256_public__DOT__load_block__146__n 
                                              << 5U)) 
                                          - (IData)(0x001fU)))) 
                                   >> 5U)] << ((IData)(0x00000020U) 
                                               - (0x0000001fU 
                                                  & (((IData)(0x01ffU) 
                                                      - 
                                                      (__Vtask_tb_sha256_public__DOT__load_block__146__n 
                                                       << 5U)) 
                                                     - (IData)(0x001fU)))))) 
                       | (__Vtask_tb_sha256_public__DOT__load_block__146__block_value
                          [(0x0000000fU & ((((IData)(0x01ffU) 
                                             - (__Vtask_tb_sha256_public__DOT__load_block__146__n 
                                                << 5U)) 
                                            - (IData)(0x001fU)) 
                                           >> 5U))] 
                          >> (0x0000001fU & (((IData)(0x01ffU) 
                                              - (__Vtask_tb_sha256_public__DOT__load_block__146__n 
                                                 << 5U)) 
                                             - (IData)(0x001fU)))));
                __Vtask_tb_sha256_public__DOT__bus_write__147__a 
                    = (0x000000ffU & ((IData)(0x10U) 
                                      + __Vtask_tb_sha256_public__DOT__load_block__146__n));
                Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                                        "@(negedge tb_sha256_public.clk)");
                co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                                     nullptr, 
                                                                     "@(negedge tb_sha256_public.clk)", 
                                                                     "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                                     44);
                vlSelfRef.tb_sha256_public__DOT__cs = 1U;
                vlSelfRef.tb_sha256_public__DOT__we = 1U;
                vlSelfRef.tb_sha256_public__DOT__address 
                    = __Vtask_tb_sha256_public__DOT__bus_write__147__a;
                vlSelfRef.tb_sha256_public__DOT__write_data 
                    = __Vtask_tb_sha256_public__DOT__bus_write__147__data;
                Vtb_sha256_public___024root____VbeforeTrig_h8ad51a32__0(vlSelf, 
                                                                        "@(posedge tb_sha256_public.clk)");
                co_await vlSelfRef.__VtrigSched_h8ad51a32__0.trigger(0U, 
                                                                     nullptr, 
                                                                     "@(posedge tb_sha256_public.clk)", 
                                                                     "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                                     45);
                co_await vlSelfRef.__VdlySched.delay(0x00000000000003e8ULL, 
                                                     nullptr, 
                                                     "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                     45);
                if (VL_UNLIKELY(((0U != vlSelfRef.tb_sha256_public__DOT__dut__DOT__tmp_read_data)))) {
                    vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__148__detail = "source_default_must_be_zero"s;
                    vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__148__code = "write_read_data"s;
                    VL_WRITEF_NX("SHA_FUNC_FAIL code=%s case=%0d %s\n[%0t] %%Fatal: tb_sha256_public.sv:28: Assertion failed in %m: public-port SHA functional suite failed\n",6, 'M',vlSymsp->name(),"tb_sha256_public.fail", 'T',-9
                                 , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__148__code)
                                 , '~',32,vlSelfRef.tb_sha256_public__DOT__current_case
                                 , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__148__detail)
                                 , '#',64,VL_TIME_UNITED_Q(1000));
                    VL_STOP_MT("/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 28, "", false);
                }
                Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                                        "@(negedge tb_sha256_public.clk)");
                co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                                     nullptr, 
                                                                     "@(negedge tb_sha256_public.clk)", 
                                                                     "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                                     47);
                vlSelfRef.tb_sha256_public__DOT__cs = 0U;
                vlSelfRef.tb_sha256_public__DOT__we = 0U;
                vlSelfRef.tb_sha256_public__DOT__address = 0U;
                vlSelfRef.tb_sha256_public__DOT__write_data = 0U;
                __Vtask_tb_sha256_public__DOT__load_block__146__n 
                    = ((IData)(1U) + __Vtask_tb_sha256_public__DOT__load_block__146__n);
            }
            __Vtask_tb_sha256_public__DOT__load_block__146__n = 0U;
            while (VL_GTS_III(32, 0x00000010U, __Vtask_tb_sha256_public__DOT__load_block__146__n)) {
                __Vtask_tb_sha256_public__DOT__bus_read__149__a 
                    = (0x000000ffU & ((IData)(0x10U) 
                                      + __Vtask_tb_sha256_public__DOT__load_block__146__n));
                __Vtask_tb_sha256_public__DOT__bus_read__149__data = 0;
                Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                                        "@(negedge tb_sha256_public.clk)");
                co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                                     nullptr, 
                                                                     "@(negedge tb_sha256_public.clk)", 
                                                                     "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                                     52);
                vlSelfRef.tb_sha256_public__DOT__cs = 1U;
                vlSelfRef.tb_sha256_public__DOT__we = 0U;
                vlSelfRef.tb_sha256_public__DOT__address 
                    = __Vtask_tb_sha256_public__DOT__bus_read__149__a;
                vlSelfRef.tb_sha256_public__DOT__write_data = 0U;
                Vtb_sha256_public___024root____VbeforeTrig_h8ad51a32__0(vlSelf, 
                                                                        "@(posedge tb_sha256_public.clk)");
                co_await vlSelfRef.__VtrigSched_h8ad51a32__0.trigger(0U, 
                                                                     nullptr, 
                                                                     "@(posedge tb_sha256_public.clk)", 
                                                                     "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                                     53);
                co_await vlSelfRef.__VdlySched.delay(0x00000000000003e8ULL, 
                                                     nullptr, 
                                                     "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                     53);
                __Vtask_tb_sha256_public__DOT__bus_read__149__data 
                    = vlSelfRef.tb_sha256_public__DOT__dut__DOT__tmp_read_data;
                Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                                        "@(negedge tb_sha256_public.clk)");
                co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                                     nullptr, 
                                                                     "@(negedge tb_sha256_public.clk)", 
                                                                     "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                                     55);
                vlSelfRef.tb_sha256_public__DOT__cs = 0U;
                vlSelfRef.tb_sha256_public__DOT__address = 0U;
                __Vtask_tb_sha256_public__DOT__load_block__146__word_value 
                    = __Vtask_tb_sha256_public__DOT__bus_read__149__data;
                if (VL_UNLIKELY(((__Vtask_tb_sha256_public__DOT__load_block__146__word_value 
                                  != (((0U == (0x0000001fU 
                                               & (((IData)(0x01ffU) 
                                                   - 
                                                   (__Vtask_tb_sha256_public__DOT__load_block__146__n 
                                                    << 5U)) 
                                                  - (IData)(0x001fU))))
                                        ? 0U : (__Vtask_tb_sha256_public__DOT__load_block__146__block_value
                                                [(((IData)(0x0000001fU) 
                                                   + 
                                                   (0x000001ffU 
                                                    & (((IData)(0x01ffU) 
                                                        - 
                                                        (__Vtask_tb_sha256_public__DOT__load_block__146__n 
                                                         << 5U)) 
                                                       - (IData)(0x001fU)))) 
                                                  >> 5U)] 
                                                << 
                                                ((IData)(0x00000020U) 
                                                 - 
                                                 (0x0000001fU 
                                                  & (((IData)(0x01ffU) 
                                                      - 
                                                      (__Vtask_tb_sha256_public__DOT__load_block__146__n 
                                                       << 5U)) 
                                                     - (IData)(0x001fU)))))) 
                                      | (__Vtask_tb_sha256_public__DOT__load_block__146__block_value
                                         [(0x0000000fU 
                                           & ((((IData)(0x01ffU) 
                                                - (__Vtask_tb_sha256_public__DOT__load_block__146__n 
                                                   << 5U)) 
                                               - (IData)(0x001fU)) 
                                              >> 5U))] 
                                         >> (0x0000001fU 
                                             & (((IData)(0x01ffU) 
                                                 - 
                                                 (__Vtask_tb_sha256_public__DOT__load_block__146__n 
                                                  << 5U)) 
                                                - (IData)(0x001fU))))))))) {
                    VL_SFORMAT_NX(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__150__detail
                                  ,"word=%0d",1, '~',32,__Vtask_tb_sha256_public__DOT__load_block__146__n);
                    vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__150__code = "block_readback"s;
                    VL_WRITEF_NX("SHA_FUNC_FAIL code=%s case=%0d %s\n[%0t] %%Fatal: tb_sha256_public.sv:28: Assertion failed in %m: public-port SHA functional suite failed\n",6, 'M',vlSymsp->name(),"tb_sha256_public.fail", 'T',-9
                                 , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__150__code)
                                 , '~',32,vlSelfRef.tb_sha256_public__DOT__current_case
                                 , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__150__detail)
                                 , '#',64,VL_TIME_UNITED_Q(1000));
                    VL_STOP_MT("/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 28, "", false);
                }
                __Vtask_tb_sha256_public__DOT__load_block__146__n 
                    = ((IData)(1U) + __Vtask_tb_sha256_public__DOT__load_block__146__n);
            }
            __Vtask_tb_sha256_public__DOT__command_block__151__block_index 
                = vlSelfRef.tb_sha256_public__DOT__j;
            __Vtask_tb_sha256_public__DOT__command_block__151__start = 0;
            __Vtask_tb_sha256_public__DOT__command_block__151__status = 0;
            __Vtask_tb_sha256_public__DOT__bus_write__152__data 
                = (((0x00000100U == vlSelfRef.tb_sha256_public__DOT__mode)
                     ? 4U : 0U) + ((0U == __Vtask_tb_sha256_public__DOT__command_block__151__block_index)
                                    ? 1U : 2U));
            __Vtask_tb_sha256_public__DOT__bus_write__152__a = 8U;
            Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                                    "@(negedge tb_sha256_public.clk)");
            co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                                 nullptr, 
                                                                 "@(negedge tb_sha256_public.clk)", 
                                                                 "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                                 44);
            vlSelfRef.tb_sha256_public__DOT__cs = 1U;
            vlSelfRef.tb_sha256_public__DOT__we = 1U;
            vlSelfRef.tb_sha256_public__DOT__address 
                = __Vtask_tb_sha256_public__DOT__bus_write__152__a;
            vlSelfRef.tb_sha256_public__DOT__write_data 
                = __Vtask_tb_sha256_public__DOT__bus_write__152__data;
            Vtb_sha256_public___024root____VbeforeTrig_h8ad51a32__0(vlSelf, 
                                                                    "@(posedge tb_sha256_public.clk)");
            co_await vlSelfRef.__VtrigSched_h8ad51a32__0.trigger(0U, 
                                                                 nullptr, 
                                                                 "@(posedge tb_sha256_public.clk)", 
                                                                 "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                                 45);
            co_await vlSelfRef.__VdlySched.delay(0x00000000000003e8ULL, 
                                                 nullptr, 
                                                 "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                 45);
            if (VL_UNLIKELY(((0U != vlSelfRef.tb_sha256_public__DOT__dut__DOT__tmp_read_data)))) {
                vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__153__detail = "source_default_must_be_zero"s;
                vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__153__code = "write_read_data"s;
                VL_WRITEF_NX("SHA_FUNC_FAIL code=%s case=%0d %s\n[%0t] %%Fatal: tb_sha256_public.sv:28: Assertion failed in %m: public-port SHA functional suite failed\n",6, 'M',vlSymsp->name(),"tb_sha256_public.fail", 'T',-9
                             , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__153__code)
                             , '~',32,vlSelfRef.tb_sha256_public__DOT__current_case
                             , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__153__detail)
                             , '#',64,VL_TIME_UNITED_Q(1000));
                VL_STOP_MT("/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 28, "", false);
            }
            Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                                    "@(negedge tb_sha256_public.clk)");
            co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                                 nullptr, 
                                                                 "@(negedge tb_sha256_public.clk)", 
                                                                 "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                                 47);
            vlSelfRef.tb_sha256_public__DOT__cs = 0U;
            vlSelfRef.tb_sha256_public__DOT__we = 0U;
            vlSelfRef.tb_sha256_public__DOT__address = 0U;
            vlSelfRef.tb_sha256_public__DOT__write_data = 0U;
            __Vtask_tb_sha256_public__DOT__command_block__151__start 
                = vlSelfRef.tb_sha256_public__DOT__cycles;
            __Vtask_tb_sha256_public__DOT__accepted__154__start = 0;
            __Vtask_tb_sha256_public__DOT__accepted__154__status = 0;
            __Vtask_tb_sha256_public__DOT__accepted__154__start 
                = vlSelfRef.tb_sha256_public__DOT__cycles;
            __Vtask_tb_sha256_public__DOT__accepted__154__status = 1U;
            while ((1U & __Vtask_tb_sha256_public__DOT__accepted__154__status)) {
                if (VL_UNLIKELY((VL_LTES_III(32, 0x00000010U, 
                                             (vlSelfRef.tb_sha256_public__DOT__cycles 
                                              - __Vtask_tb_sha256_public__DOT__accepted__154__start))))) {
                    vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__155__detail = "limit=16"s;
                    vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__155__code = "accept_watchdog"s;
                    VL_WRITEF_NX("SHA_FUNC_FAIL code=%s case=%0d %s\n[%0t] %%Fatal: tb_sha256_public.sv:28: Assertion failed in %m: public-port SHA functional suite failed\n",6, 'M',vlSymsp->name(),"tb_sha256_public.fail", 'T',-9
                                 , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__155__code)
                                 , '~',32,vlSelfRef.tb_sha256_public__DOT__current_case
                                 , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__155__detail)
                                 , '#',64,VL_TIME_UNITED_Q(1000));
                    VL_STOP_MT("/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 28, "", false);
                }
                __Vtask_tb_sha256_public__DOT__bus_read__156__a = 9U;
                __Vtask_tb_sha256_public__DOT__bus_read__156__data = 0;
                Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                                        "@(negedge tb_sha256_public.clk)");
                co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                                     nullptr, 
                                                                     "@(negedge tb_sha256_public.clk)", 
                                                                     "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                                     52);
                vlSelfRef.tb_sha256_public__DOT__cs = 1U;
                vlSelfRef.tb_sha256_public__DOT__we = 0U;
                vlSelfRef.tb_sha256_public__DOT__address 
                    = __Vtask_tb_sha256_public__DOT__bus_read__156__a;
                vlSelfRef.tb_sha256_public__DOT__write_data = 0U;
                Vtb_sha256_public___024root____VbeforeTrig_h8ad51a32__0(vlSelf, 
                                                                        "@(posedge tb_sha256_public.clk)");
                co_await vlSelfRef.__VtrigSched_h8ad51a32__0.trigger(0U, 
                                                                     nullptr, 
                                                                     "@(posedge tb_sha256_public.clk)", 
                                                                     "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                                     53);
                co_await vlSelfRef.__VdlySched.delay(0x00000000000003e8ULL, 
                                                     nullptr, 
                                                     "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                     53);
                __Vtask_tb_sha256_public__DOT__bus_read__156__data 
                    = vlSelfRef.tb_sha256_public__DOT__dut__DOT__tmp_read_data;
                Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                                        "@(negedge tb_sha256_public.clk)");
                co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                                     nullptr, 
                                                                     "@(negedge tb_sha256_public.clk)", 
                                                                     "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                                     55);
                vlSelfRef.tb_sha256_public__DOT__cs = 0U;
                vlSelfRef.tb_sha256_public__DOT__address = 0U;
                __Vtask_tb_sha256_public__DOT__accepted__154__status 
                    = __Vtask_tb_sha256_public__DOT__bus_read__156__data;
            }
            if (VL_UNLIKELY(((2U & __Vtask_tb_sha256_public__DOT__accepted__154__status)))) {
                vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__157__detail = "stale_digest_valid_not_cleared"s;
                vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__157__code = "accept_valid"s;
                VL_WRITEF_NX("SHA_FUNC_FAIL code=%s case=%0d %s\n[%0t] %%Fatal: tb_sha256_public.sv:28: Assertion failed in %m: public-port SHA functional suite failed\n",6, 'M',vlSymsp->name(),"tb_sha256_public.fail", 'T',-9
                             , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__157__code)
                             , '~',32,vlSelfRef.tb_sha256_public__DOT__current_case
                             , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__157__detail)
                             , '#',64,VL_TIME_UNITED_Q(1000));
                VL_STOP_MT("/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 28, "", false);
            }
            if (VL_UNLIKELY(((0U != (__Vtask_tb_sha256_public__DOT__accepted__154__status 
                                     >> 2U))))) {
                vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__158__detail = "nonzero_reserved_bits"s;
                vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__158__code = "status_reserved"s;
                VL_WRITEF_NX("SHA_FUNC_FAIL code=%s case=%0d %s\n[%0t] %%Fatal: tb_sha256_public.sv:28: Assertion failed in %m: public-port SHA functional suite failed\n",6, 'M',vlSymsp->name(),"tb_sha256_public.fail", 'T',-9
                             , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__158__code)
                             , '~',32,vlSelfRef.tb_sha256_public__DOT__current_case
                             , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__158__detail)
                             , '#',64,VL_TIME_UNITED_Q(1000));
                VL_STOP_MT("/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 28, "", false);
            }
            __Vtask_tb_sha256_public__DOT__command_block__151__status = 0U;
            while ((3U != (3U & __Vtask_tb_sha256_public__DOT__command_block__151__status))) {
                if (VL_UNLIKELY((VL_LTES_III(32, 0x00000100U, 
                                             (vlSelfRef.tb_sha256_public__DOT__cycles 
                                              - __Vtask_tb_sha256_public__DOT__command_block__151__start))))) {
                    vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__159__detail = "limit=256"s;
                    vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__159__code = "completion_watchdog"s;
                    VL_WRITEF_NX("SHA_FUNC_FAIL code=%s case=%0d %s\n[%0t] %%Fatal: tb_sha256_public.sv:28: Assertion failed in %m: public-port SHA functional suite failed\n",6, 'M',vlSymsp->name(),"tb_sha256_public.fail", 'T',-9
                                 , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__159__code)
                                 , '~',32,vlSelfRef.tb_sha256_public__DOT__current_case
                                 , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__159__detail)
                                 , '#',64,VL_TIME_UNITED_Q(1000));
                    VL_STOP_MT("/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 28, "", false);
                }
                __Vtask_tb_sha256_public__DOT__bus_read__160__a = 9U;
                __Vtask_tb_sha256_public__DOT__bus_read__160__data = 0;
                Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                                        "@(negedge tb_sha256_public.clk)");
                co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                                     nullptr, 
                                                                     "@(negedge tb_sha256_public.clk)", 
                                                                     "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                                     52);
                vlSelfRef.tb_sha256_public__DOT__cs = 1U;
                vlSelfRef.tb_sha256_public__DOT__we = 0U;
                vlSelfRef.tb_sha256_public__DOT__address 
                    = __Vtask_tb_sha256_public__DOT__bus_read__160__a;
                vlSelfRef.tb_sha256_public__DOT__write_data = 0U;
                Vtb_sha256_public___024root____VbeforeTrig_h8ad51a32__0(vlSelf, 
                                                                        "@(posedge tb_sha256_public.clk)");
                co_await vlSelfRef.__VtrigSched_h8ad51a32__0.trigger(0U, 
                                                                     nullptr, 
                                                                     "@(posedge tb_sha256_public.clk)", 
                                                                     "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                                     53);
                co_await vlSelfRef.__VdlySched.delay(0x00000000000003e8ULL, 
                                                     nullptr, 
                                                     "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                     53);
                __Vtask_tb_sha256_public__DOT__bus_read__160__data 
                    = vlSelfRef.tb_sha256_public__DOT__dut__DOT__tmp_read_data;
                Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                                        "@(negedge tb_sha256_public.clk)");
                co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                                     nullptr, 
                                                                     "@(negedge tb_sha256_public.clk)", 
                                                                     "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                                     55);
                vlSelfRef.tb_sha256_public__DOT__cs = 0U;
                vlSelfRef.tb_sha256_public__DOT__address = 0U;
                __Vtask_tb_sha256_public__DOT__command_block__151__status 
                    = __Vtask_tb_sha256_public__DOT__bus_read__160__data;
                if (VL_UNLIKELY(((0U != (__Vtask_tb_sha256_public__DOT__command_block__151__status 
                                         >> 2U))))) {
                    vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__161__detail = "nonzero_reserved_bits"s;
                    vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__161__code = "status_reserved"s;
                    VL_WRITEF_NX("SHA_FUNC_FAIL code=%s case=%0d %s\n[%0t] %%Fatal: tb_sha256_public.sv:28: Assertion failed in %m: public-port SHA functional suite failed\n",6, 'M',vlSymsp->name(),"tb_sha256_public.fail", 'T',-9
                                 , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__161__code)
                                 , '~',32,vlSelfRef.tb_sha256_public__DOT__current_case
                                 , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__161__detail)
                                 , '#',64,VL_TIME_UNITED_Q(1000));
                    VL_STOP_MT("/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 28, "", false);
                }
            }
            vlSelfRef.tb_sha256_public__DOT__completed_blocks 
                = ((IData)(1U) + vlSelfRef.tb_sha256_public__DOT__completed_blocks);
            VL_WRITEF_NX("SHA_FUNC_BLOCK case=%0d index=%0d accepted=1 wait_cycles=%0d\n",3
                         , '~',32,vlSelfRef.tb_sha256_public__DOT__current_case
                         , '~',32,__Vtask_tb_sha256_public__DOT__command_block__151__block_index
                         , '~',32,(vlSelfRef.tb_sha256_public__DOT__cycles 
                                   - __Vtask_tb_sha256_public__DOT__command_block__151__start));
            vlSelfRef.tb_sha256_public__DOT__j = ((IData)(1U) 
                                                  + vlSelfRef.tb_sha256_public__DOT__j);
        }
        VL_ASSIGN_W(256, vlSelfRef.tb_sha256_public__DOT__observed_digest, Vtb_sha256_public__ConstPool__CONST_h9e67c271_0);
        vlSelfRef.tb_sha256_public__DOT__k = 0U;
        while (VL_GTS_III(32, 8U, vlSelfRef.tb_sha256_public__DOT__k)) {
            __Vtask_tb_sha256_public__DOT__bus_read__162__a 
                = (0x000000ffU & ((IData)(0x20U) + vlSelfRef.tb_sha256_public__DOT__k));
            __Vtask_tb_sha256_public__DOT__bus_read__162__data = 0;
            Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                                    "@(negedge tb_sha256_public.clk)");
            co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                                 nullptr, 
                                                                 "@(negedge tb_sha256_public.clk)", 
                                                                 "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                                 52);
            vlSelfRef.tb_sha256_public__DOT__cs = 1U;
            vlSelfRef.tb_sha256_public__DOT__we = 0U;
            vlSelfRef.tb_sha256_public__DOT__address 
                = __Vtask_tb_sha256_public__DOT__bus_read__162__a;
            vlSelfRef.tb_sha256_public__DOT__write_data = 0U;
            Vtb_sha256_public___024root____VbeforeTrig_h8ad51a32__0(vlSelf, 
                                                                    "@(posedge tb_sha256_public.clk)");
            co_await vlSelfRef.__VtrigSched_h8ad51a32__0.trigger(0U, 
                                                                 nullptr, 
                                                                 "@(posedge tb_sha256_public.clk)", 
                                                                 "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                                 53);
            co_await vlSelfRef.__VdlySched.delay(0x00000000000003e8ULL, 
                                                 nullptr, 
                                                 "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                 53);
            __Vtask_tb_sha256_public__DOT__bus_read__162__data 
                = vlSelfRef.tb_sha256_public__DOT__dut__DOT__tmp_read_data;
            Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(vlSelf, 
                                                                    "@(negedge tb_sha256_public.clk)");
            co_await vlSelfRef.__VtrigSched_h8ad519f3__0.trigger(0U, 
                                                                 nullptr, 
                                                                 "@(negedge tb_sha256_public.clk)", 
                                                                 "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                                 55);
            vlSelfRef.tb_sha256_public__DOT__cs = 0U;
            vlSelfRef.tb_sha256_public__DOT__address = 0U;
            vlSelfRef.tb_sha256_public__DOT__value 
                = __Vtask_tb_sha256_public__DOT__bus_read__162__data;
            VL_ASSIGNSEL_WI(256, 32, (0x000000ffU & 
                                      (((IData)(0xffU) 
                                        - (vlSelfRef.tb_sha256_public__DOT__k 
                                           << 5U)) 
                                       - (IData)(0x1fU))), vlSelfRef.tb_sha256_public__DOT__observed_digest, vlSelfRef.tb_sha256_public__DOT__value);
            if (VL_UNLIKELY(((((0x00000100U == vlSelfRef.tb_sha256_public__DOT__mode) 
                               | VL_GTS_III(32, 7U, vlSelfRef.tb_sha256_public__DOT__k)) 
                              & (vlSelfRef.tb_sha256_public__DOT__value 
                                 != (((0U == (0x0000001fU 
                                              & (((IData)(0xffU) 
                                                  - 
                                                  (vlSelfRef.tb_sha256_public__DOT__k 
                                                   << 5U)) 
                                                 - (IData)(0x1fU))))
                                       ? 0U : (vlSelfRef.tb_sha256_public__DOT__expected_digest
                                               [(((IData)(0x0000001fU) 
                                                  + 
                                                  (0x000000ffU 
                                                   & (((IData)(0xffU) 
                                                       - 
                                                       (vlSelfRef.tb_sha256_public__DOT__k 
                                                        << 5U)) 
                                                      - (IData)(0x1fU)))) 
                                                 >> 5U)] 
                                               << ((IData)(0x00000020U) 
                                                   - 
                                                   (0x0000001fU 
                                                    & (((IData)(0xffU) 
                                                        - 
                                                        (vlSelfRef.tb_sha256_public__DOT__k 
                                                         << 5U)) 
                                                       - (IData)(0x1fU)))))) 
                                     | (vlSelfRef.tb_sha256_public__DOT__expected_digest
                                        [(7U & ((((IData)(0xffU) 
                                                  - 
                                                  (vlSelfRef.tb_sha256_public__DOT__k 
                                                   << 5U)) 
                                                 - (IData)(0x1fU)) 
                                                >> 5U))] 
                                        >> (0x0000001fU 
                                            & (((IData)(0xffU) 
                                                - (vlSelfRef.tb_sha256_public__DOT__k 
                                                   << 5U)) 
                                               - (IData)(0x1fU)))))))))) {
                VL_SFORMAT_NX(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__163__detail
                              ,"word=%0d expected=%08x observed=%08x",3
                              , '~',32,vlSelfRef.tb_sha256_public__DOT__k
                              , '#',32,(((0U == (0x0000001fU 
                                                 & (((IData)(0xffU) 
                                                     - 
                                                     (vlSelfRef.tb_sha256_public__DOT__k 
                                                      << 5U)) 
                                                    - (IData)(0x1fU))))
                                          ? 0U : (vlSelfRef.tb_sha256_public__DOT__expected_digest
                                                  [
                                                  (((IData)(0x0000001fU) 
                                                    + 
                                                    (0x000000ffU 
                                                     & (((IData)(0xffU) 
                                                         - 
                                                         (vlSelfRef.tb_sha256_public__DOT__k 
                                                          << 5U)) 
                                                        - (IData)(0x1fU)))) 
                                                   >> 5U)] 
                                                  << 
                                                  ((IData)(0x00000020U) 
                                                   - 
                                                   (0x0000001fU 
                                                    & (((IData)(0xffU) 
                                                        - 
                                                        (vlSelfRef.tb_sha256_public__DOT__k 
                                                         << 5U)) 
                                                       - (IData)(0x1fU)))))) 
                                        | (vlSelfRef.tb_sha256_public__DOT__expected_digest
                                           [(7U & (
                                                   (((IData)(0xffU) 
                                                     - 
                                                     (vlSelfRef.tb_sha256_public__DOT__k 
                                                      << 5U)) 
                                                    - (IData)(0x1fU)) 
                                                   >> 5U))] 
                                           >> (0x0000001fU 
                                               & (((IData)(0xffU) 
                                                   - 
                                                   (vlSelfRef.tb_sha256_public__DOT__k 
                                                    << 5U)) 
                                                  - (IData)(0x1fU)))))
                              , '#',32,vlSelfRef.tb_sha256_public__DOT__value);
                vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__163__code = "digest"s;
                VL_WRITEF_NX("SHA_FUNC_FAIL code=%s case=%0d %s\n[%0t] %%Fatal: tb_sha256_public.sv:28: Assertion failed in %m: public-port SHA functional suite failed\n",6, 'M',vlSymsp->name(),"tb_sha256_public.fail", 'T',-9
                             , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__163__code)
                             , '~',32,vlSelfRef.tb_sha256_public__DOT__current_case
                             , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__163__detail)
                             , '#',64,VL_TIME_UNITED_Q(1000));
                VL_STOP_MT("/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 28, "", false);
            }
            vlSelfRef.tb_sha256_public__DOT__k = ((IData)(1U) 
                                                  + vlSelfRef.tb_sha256_public__DOT__k);
        }
        VL_WRITEF_NX("SHA_FUNC_CASE index=%0d mode=%0d blocks=%0d digest=%064x cycles=%0d\n",5
                     , '~',32,tb_sha256_public__DOT__i
                     , '~',32,vlSelfRef.tb_sha256_public__DOT__mode
                     , '~',32,vlSelfRef.tb_sha256_public__DOT__block_count
                     , '#',256,vlSelfRef.tb_sha256_public__DOT__observed_digest.data()
                     , '~',32,(vlSelfRef.tb_sha256_public__DOT__cycles 
                               - vlSelfRef.tb_sha256_public__DOT__case_start));
        vlSelfRef.tb_sha256_public__DOT__completed_cases 
            = ((IData)(1U) + vlSelfRef.tb_sha256_public__DOT__completed_cases);
        vlSelfRef.tb_sha256_public__DOT__current_case = 0xffffffffU;
        tb_sha256_public__DOT__i = ((IData)(1U) + tb_sha256_public__DOT__i);
    }
    tb_sha256_public__DOT__scan = VL_FSCANF_INX(tb_sha256_public__DOT__fd,"%s %d",2
                                                , 'S',&(vlSelfRef.tb_sha256_public__DOT__end_tag)
                                                , '#',32,&(vlSelfRef.tb_sha256_public__DOT__end_count)) ;
    if (VL_UNLIKELY(((((2U != tb_sha256_public__DOT__scan) 
                       | ("END"s != vlSelfRef.tb_sha256_public__DOT__end_tag)) 
                      | (vlSelfRef.tb_sha256_public__DOT__end_count 
                         != vlSelfRef.tb_sha256_public__DOT__total_cases))))) {
        vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__164__detail = "missing_end_marker"s;
        vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__164__code = "vectors"s;
        VL_WRITEF_NX("SHA_FUNC_FAIL code=%s case=%0d %s\n[%0t] %%Fatal: tb_sha256_public.sv:28: Assertion failed in %m: public-port SHA functional suite failed\n",6, 'M',vlSymsp->name(),"tb_sha256_public.fail", 'T',-9
                     , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__164__code)
                     , '~',32,vlSelfRef.tb_sha256_public__DOT__current_case
                     , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__164__detail)
                     , '#',64,VL_TIME_UNITED_Q(1000));
        VL_STOP_MT("/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 28, "", false);
    }
    tb_sha256_public__DOT__scan = VL_FSCANF_INX(tb_sha256_public__DOT__fd,"%s",1
                                                , 'S',&(vlSelfRef.tb_sha256_public__DOT__extra)) ;
    if (VL_UNLIKELY(((1U == tb_sha256_public__DOT__scan)))) {
        vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__165__detail = "trailing_tokens"s;
        vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__165__code = "vectors"s;
        VL_WRITEF_NX("SHA_FUNC_FAIL code=%s case=%0d %s\n[%0t] %%Fatal: tb_sha256_public.sv:28: Assertion failed in %m: public-port SHA functional suite failed\n",6, 'M',vlSymsp->name(),"tb_sha256_public.fail", 'T',-9
                     , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__165__code)
                     , '~',32,vlSelfRef.tb_sha256_public__DOT__current_case
                     , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__165__detail)
                     , '#',64,VL_TIME_UNITED_Q(1000));
        VL_STOP_MT("/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 28, "", false);
    }
    VL_FCLOSE_I(tb_sha256_public__DOT__fd); vlSelfRef.__Vtask_tb_sha256_public__DOT__protocol__166__name = "command_sequence"s;
    vlSelfRef.tb_sha256_public__DOT__protocol_count 
        = ((IData)(1U) + vlSelfRef.tb_sha256_public__DOT__protocol_count);
    VL_WRITEF_NX("SHA_FUNC_PROTOCOL name=%s\n",1, 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__protocol__166__name));
    vlSelfRef.__Vtask_tb_sha256_public__DOT__protocol__167__name = "idle_gaps"s;
    vlSelfRef.tb_sha256_public__DOT__protocol_count 
        = ((IData)(1U) + vlSelfRef.tb_sha256_public__DOT__protocol_count);
    VL_WRITEF_NX("SHA_FUNC_PROTOCOL name=%s\n",1, 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__protocol__167__name));
    vlSelfRef.__Vtask_tb_sha256_public__DOT__protocol__168__name = "consecutive"s;
    vlSelfRef.tb_sha256_public__DOT__protocol_count 
        = ((IData)(1U) + vlSelfRef.tb_sha256_public__DOT__protocol_count);
    VL_WRITEF_NX("SHA_FUNC_PROTOCOL name=%s\n",1, 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__protocol__168__name));
    vlSelfRef.__Vtask_tb_sha256_public__DOT__protocol__169__name = "alternating_modes"s;
    vlSelfRef.tb_sha256_public__DOT__protocol_count 
        = ((IData)(1U) + vlSelfRef.tb_sha256_public__DOT__protocol_count);
    VL_WRITEF_NX("SHA_FUNC_PROTOCOL name=%s\nSHA_FUNC_DONE cases=%0d blocks=%0d protocol=%0d mismatches=0 cycles=%0d\n",5
                 , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__protocol__169__name)
                 , '~',32,vlSelfRef.tb_sha256_public__DOT__completed_cases
                 , '~',32,vlSelfRef.tb_sha256_public__DOT__completed_blocks
                 , '~',32,vlSelfRef.tb_sha256_public__DOT__protocol_count
                 , '~',32,vlSelfRef.tb_sha256_public__DOT__cycles);
    VL_FINISH_MT("/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 204, "");
    co_return;
}

VlCoroutine Vtb_sha256_public___024root___eval_initial__TOP__Vtiming__1(Vtb_sha256_public___024root* vlSelf) {
    VL_DEBUG_IF(VL_DBG_MSGF("+    Vtb_sha256_public___024root___eval_initial__TOP__Vtiming__1\n"); );
    Vtb_sha256_public__Syms* const __restrict vlSymsp VL_ATTR_UNUSED = vlSelf->vlSymsp;
    auto& vlSelfRef = std::ref(*vlSelf).get();
    // Body
    while (VL_LIKELY(!vlSymsp->_vm_contextp__->gotFinish())) {
        co_await vlSelfRef.__VdlySched.delay(0x0000000000001388ULL, 
                                             nullptr, 
                                             "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                             13);
        vlSelfRef.tb_sha256_public__DOT__clk = (1U 
                                                & (~ (IData)(vlSelfRef.tb_sha256_public__DOT__clk)));
    }
    co_return;
}

VlCoroutine Vtb_sha256_public___024root___eval_initial__TOP__Vtiming__2(Vtb_sha256_public___024root* vlSelf) {
    VL_DEBUG_IF(VL_DBG_MSGF("+    Vtb_sha256_public___024root___eval_initial__TOP__Vtiming__2\n"); );
    Vtb_sha256_public__Syms* const __restrict vlSymsp VL_ATTR_UNUSED = vlSelf->vlSymsp;
    auto& vlSelfRef = std::ref(*vlSelf).get();
    // Body
    while (VL_LIKELY(!vlSymsp->_vm_contextp__->gotFinish())) {
        Vtb_sha256_public___024root____VbeforeTrig_h8ad51a32__0(vlSelf, 
                                                                "@(posedge tb_sha256_public.clk)");
        co_await vlSelfRef.__VtrigSched_h8ad51a32__0.trigger(0U, 
                                                             nullptr, 
                                                             "@(posedge tb_sha256_public.clk)", 
                                                             "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                                             34);
        co_await vlSelfRef.__VdlySched.delay(0x00000000000003e8ULL, 
                                             nullptr, 
                                             "/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 
                                             35);
        vlSelfRef.tb_sha256_public__DOT__cycles = ((IData)(1U) 
                                                   + vlSelfRef.tb_sha256_public__DOT__cycles);
        if (VL_UNLIKELY(((VL_LTES_III(32, 0U, vlSelfRef.tb_sha256_public__DOT__current_case) 
                          & VL_LTS_III(32, 0x00002710U, 
                                       (vlSelfRef.tb_sha256_public__DOT__cycles 
                                        - vlSelfRef.tb_sha256_public__DOT__case_start)))))) {
            vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__1__detail = "limit=10000"s;
            vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__1__code = "message_watchdog"s;
            VL_WRITEF_NX("SHA_FUNC_FAIL code=%s case=%0d %s\n[%0t] %%Fatal: tb_sha256_public.sv:28: Assertion failed in %m: public-port SHA functional suite failed\n",6, 'M',vlSymsp->name(),"tb_sha256_public.fail", 'T',-9
                         , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__1__code)
                         , '~',32,vlSelfRef.tb_sha256_public__DOT__current_case
                         , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__1__detail)
                         , '#',64,VL_TIME_UNITED_Q(1000));
            VL_STOP_MT("/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 28, "", false);
        }
        if (VL_UNLIKELY(((VL_LTS_III(32, 0U, vlSelfRef.tb_sha256_public__DOT__total_cases) 
                          & VL_GTS_III(32, vlSelfRef.tb_sha256_public__DOT__cycles, 
                                       VL_MULS_III(32, (IData)(0x00002710U), 
                                                   ((IData)(1U) 
                                                    + vlSelfRef.tb_sha256_public__DOT__total_cases))))))) {
            vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__2__detail = "cycle_bound"s;
            vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__2__code = "suite_watchdog"s;
            VL_WRITEF_NX("SHA_FUNC_FAIL code=%s case=%0d %s\n[%0t] %%Fatal: tb_sha256_public.sv:28: Assertion failed in %m: public-port SHA functional suite failed\n",6, 'M',vlSymsp->name(),"tb_sha256_public.fail", 'T',-9
                         , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__2__code)
                         , '~',32,vlSelfRef.tb_sha256_public__DOT__current_case
                         , 'S',&(vlSelfRef.__Vtask_tb_sha256_public__DOT__fail__2__detail)
                         , '#',64,VL_TIME_UNITED_Q(1000));
            VL_STOP_MT("/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 28, "", false);
        }
    }
    co_return;
}

bool Vtb_sha256_public___024root___trigger_anySet__act(const VlUnpacked<QData/*63:0*/, 1> &in) {
    VL_DEBUG_IF(VL_DBG_MSGF("+    Vtb_sha256_public___024root___trigger_anySet__act\n"); );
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

void Vtb_sha256_public___024root___nba_sequent__TOP__0(Vtb_sha256_public___024root* vlSelf) {
    VL_DEBUG_IF(VL_DBG_MSGF("+    Vtb_sha256_public___024root___nba_sequent__TOP__0\n"); );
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
    IData/*31:0*/ __VdlyVal__tb_sha256_public__DOT__dut__DOT__block_reg__v0;
    __VdlyVal__tb_sha256_public__DOT__dut__DOT__block_reg__v0 = 0;
    CData/*3:0*/ __VdlyDim0__tb_sha256_public__DOT__dut__DOT__block_reg__v0;
    __VdlyDim0__tb_sha256_public__DOT__dut__DOT__block_reg__v0 = 0;
    CData/*0:0*/ __VdlySet__tb_sha256_public__DOT__dut__DOT__block_reg__v0;
    __VdlySet__tb_sha256_public__DOT__dut__DOT__block_reg__v0 = 0;
    CData/*0:0*/ __VdlySet__tb_sha256_public__DOT__dut__DOT__block_reg__v1;
    __VdlySet__tb_sha256_public__DOT__dut__DOT__block_reg__v1 = 0;
    IData/*31:0*/ __VdlyVal__tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem__v0;
    __VdlyVal__tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem__v0 = 0;
    CData/*0:0*/ __VdlySet__tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem__v0;
    __VdlySet__tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem__v0 = 0;
    IData/*31:0*/ __VdlyVal__tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem__v1;
    __VdlyVal__tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem__v1 = 0;
    IData/*31:0*/ __VdlyVal__tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem__v2;
    __VdlyVal__tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem__v2 = 0;
    IData/*31:0*/ __VdlyVal__tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem__v3;
    __VdlyVal__tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem__v3 = 0;
    IData/*31:0*/ __VdlyVal__tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem__v4;
    __VdlyVal__tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem__v4 = 0;
    IData/*31:0*/ __VdlyVal__tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem__v5;
    __VdlyVal__tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem__v5 = 0;
    IData/*31:0*/ __VdlyVal__tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem__v6;
    __VdlyVal__tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem__v6 = 0;
    IData/*31:0*/ __VdlyVal__tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem__v7;
    __VdlyVal__tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem__v7 = 0;
    IData/*31:0*/ __VdlyVal__tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem__v8;
    __VdlyVal__tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem__v8 = 0;
    IData/*31:0*/ __VdlyVal__tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem__v9;
    __VdlyVal__tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem__v9 = 0;
    IData/*31:0*/ __VdlyVal__tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem__v10;
    __VdlyVal__tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem__v10 = 0;
    IData/*31:0*/ __VdlyVal__tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem__v11;
    __VdlyVal__tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem__v11 = 0;
    IData/*31:0*/ __VdlyVal__tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem__v12;
    __VdlyVal__tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem__v12 = 0;
    IData/*31:0*/ __VdlyVal__tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem__v13;
    __VdlyVal__tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem__v13 = 0;
    IData/*31:0*/ __VdlyVal__tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem__v14;
    __VdlyVal__tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem__v14 = 0;
    IData/*31:0*/ __VdlyVal__tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem__v15;
    __VdlyVal__tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem__v15 = 0;
    CData/*0:0*/ __VdlySet__tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem__v16;
    __VdlySet__tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem__v16 = 0;
    // Body
    __VdlySet__tb_sha256_public__DOT__dut__DOT__block_reg__v0 = 0U;
    __VdlySet__tb_sha256_public__DOT__dut__DOT__block_reg__v1 = 0U;
    __VdlySet__tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem__v0 = 0U;
    __VdlySet__tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem__v16 = 0U;
    vlSelfRef.tb_sha256_public__DOT__dut__DOT__digest_valid_reg 
        = ((IData)(vlSelfRef.tb_sha256_public__DOT__reset_n) 
           && (IData)(vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__digest_valid_reg));
    vlSelfRef.tb_sha256_public__DOT__dut__DOT__next_reg 
        = ((IData)(vlSelfRef.tb_sha256_public__DOT__reset_n) 
           && (IData)(vlSelfRef.tb_sha256_public__DOT__dut__DOT__next_new));
    vlSelfRef.tb_sha256_public__DOT__dut__DOT__init_reg 
        = ((IData)(vlSelfRef.tb_sha256_public__DOT__reset_n) 
           && (IData)(vlSelfRef.tb_sha256_public__DOT__dut__DOT__init_new));
    vlSelfRef.tb_sha256_public__DOT__dut__DOT__ready_reg 
        = ((IData)(vlSelfRef.tb_sha256_public__DOT__reset_n) 
           && (0U == (IData)(vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__sha256_ctrl_reg)));
    if (vlSelfRef.tb_sha256_public__DOT__reset_n) {
        if (vlSelfRef.tb_sha256_public__DOT__dut__DOT__block_we) {
            __VdlyVal__tb_sha256_public__DOT__dut__DOT__block_reg__v0 
                = vlSelfRef.tb_sha256_public__DOT__write_data;
            __VdlyDim0__tb_sha256_public__DOT__dut__DOT__block_reg__v0 
                = (0x0000000fU & (IData)(vlSelfRef.tb_sha256_public__DOT__address));
            __VdlySet__tb_sha256_public__DOT__dut__DOT__block_reg__v0 = 1U;
        }
        if (vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem_we) {
            __VdlyVal__tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem__v0 
                = vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem00_new;
            __VdlySet__tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem__v0 = 1U;
            __VdlyVal__tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem__v1 
                = vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem01_new;
            __VdlyVal__tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem__v2 
                = vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem02_new;
            __VdlyVal__tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem__v3 
                = vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem03_new;
            __VdlyVal__tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem__v4 
                = vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem04_new;
            __VdlyVal__tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem__v5 
                = vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem05_new;
            __VdlyVal__tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem__v6 
                = vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem06_new;
            __VdlyVal__tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem__v7 
                = vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem07_new;
            __VdlyVal__tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem__v8 
                = vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem08_new;
            __VdlyVal__tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem__v9 
                = vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem09_new;
            __VdlyVal__tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem__v10 
                = vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem10_new;
            __VdlyVal__tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem__v11 
                = vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem11_new;
            __VdlyVal__tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem__v12 
                = vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem12_new;
            __VdlyVal__tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem__v13 
                = vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem13_new;
            __VdlyVal__tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem__v14 
                = vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem14_new;
            __VdlyVal__tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem__v15 
                = vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem15_new;
        }
        if (vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__a_h_we) {
            vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__d_reg 
                = vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__d_new;
            vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__c_reg 
                = vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__c_new;
            vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__b_reg 
                = vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__b_new;
            vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__a_reg 
                = vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__a_new;
            vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__h_reg 
                = vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__h_new;
            vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__f_reg 
                = vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__f_new;
            vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__g_reg 
                = vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__g_new;
            vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__e_reg 
                = vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__e_new;
        }
        if (vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__t_ctr_we) {
            vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__t_ctr_reg 
                = vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__t_ctr_new;
        }
        if (vlSelfRef.tb_sha256_public__DOT__dut__DOT__mode_we) {
            vlSelfRef.tb_sha256_public__DOT__dut__DOT__mode_reg 
                = vlSelfRef.tb_sha256_public__DOT__dut__DOT__mode_new;
        }
        if (vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_ctr_we) {
            vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_ctr_reg 
                = vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_ctr_new;
        }
        if (vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__digest_valid_reg) {
            vlSelfRef.tb_sha256_public__DOT__dut__DOT__digest_reg[0U] 
                = vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H7_reg;
            vlSelfRef.tb_sha256_public__DOT__dut__DOT__digest_reg[1U] 
                = vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H6_reg;
            vlSelfRef.tb_sha256_public__DOT__dut__DOT__digest_reg[2U] 
                = (IData)((((QData)((IData)(vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H4_reg)) 
                            << 0x00000020U) | (QData)((IData)(vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H5_reg))));
            vlSelfRef.tb_sha256_public__DOT__dut__DOT__digest_reg[3U] 
                = (IData)(((((QData)((IData)(vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H4_reg)) 
                             << 0x00000020U) | (QData)((IData)(vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H5_reg))) 
                           >> 0x00000020U));
            vlSelfRef.tb_sha256_public__DOT__dut__DOT__digest_reg[4U] 
                = vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H3_reg;
            vlSelfRef.tb_sha256_public__DOT__dut__DOT__digest_reg[5U] 
                = vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H2_reg;
            vlSelfRef.tb_sha256_public__DOT__dut__DOT__digest_reg[6U] 
                = (IData)((((QData)((IData)(vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H0_reg)) 
                            << 0x00000020U) | (QData)((IData)(vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H1_reg))));
            vlSelfRef.tb_sha256_public__DOT__dut__DOT__digest_reg[7U] 
                = (IData)(((((QData)((IData)(vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H0_reg)) 
                             << 0x00000020U) | (QData)((IData)(vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H1_reg))) 
                           >> 0x00000020U));
        }
        if (vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__digest_valid_we) {
            vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__digest_valid_reg 
                = vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__digest_valid_new;
        }
        if (vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H_we) {
            vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H1_reg 
                = vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H1_new;
            vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H2_reg 
                = vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H2_new;
            vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H3_reg 
                = vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H3_new;
            vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H5_reg 
                = vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H5_new;
            vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H6_reg 
                = vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H6_new;
            vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H7_reg 
                = vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H7_new;
            vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H0_reg 
                = vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H0_new;
            vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H4_reg 
                = vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H4_new;
        }
        if (vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__sha256_ctrl_we) {
            vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__sha256_ctrl_reg 
                = vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__sha256_ctrl_new;
        }
    } else {
        __VdlySet__tb_sha256_public__DOT__dut__DOT__block_reg__v1 = 1U;
        __VdlySet__tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem__v16 = 1U;
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__d_reg = 0U;
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__c_reg = 0U;
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__b_reg = 0U;
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__a_reg = 0U;
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__h_reg = 0U;
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__t_ctr_reg = 0U;
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__f_reg = 0U;
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__g_reg = 0U;
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__e_reg = 0U;
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__mode_reg = 1U;
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_ctr_reg = 0U;
        VL_ASSIGN_W(256, vlSelfRef.tb_sha256_public__DOT__dut__DOT__digest_reg, Vtb_sha256_public__ConstPool__CONST_h9e67c271_0);
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__digest_valid_reg = 0U;
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H1_reg = 0U;
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H2_reg = 0U;
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H3_reg = 0U;
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H5_reg = 0U;
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H6_reg = 0U;
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H7_reg = 0U;
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H0_reg = 0U;
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__H4_reg = 0U;
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__sha256_ctrl_reg = 0U;
    }
    if (__VdlySet__tb_sha256_public__DOT__dut__DOT__block_reg__v0) {
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__block_reg[__VdlyDim0__tb_sha256_public__DOT__dut__DOT__block_reg__v0] 
            = __VdlyVal__tb_sha256_public__DOT__dut__DOT__block_reg__v0;
    }
    if (__VdlySet__tb_sha256_public__DOT__dut__DOT__block_reg__v1) {
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__block_reg[0U] = 0U;
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__block_reg[1U] = 0U;
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__block_reg[2U] = 0U;
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__block_reg[3U] = 0U;
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__block_reg[4U] = 0U;
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__block_reg[5U] = 0U;
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__block_reg[6U] = 0U;
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__block_reg[7U] = 0U;
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__block_reg[8U] = 0U;
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__block_reg[9U] = 0U;
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__block_reg[10U] = 0U;
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__block_reg[11U] = 0U;
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__block_reg[12U] = 0U;
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__block_reg[13U] = 0U;
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__block_reg[14U] = 0U;
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__block_reg[15U] = 0U;
    }
    if (__VdlySet__tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem__v0) {
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem[0U] 
            = __VdlyVal__tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem__v0;
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem[1U] 
            = __VdlyVal__tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem__v1;
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem[2U] 
            = __VdlyVal__tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem__v2;
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem[3U] 
            = __VdlyVal__tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem__v3;
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem[4U] 
            = __VdlyVal__tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem__v4;
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem[5U] 
            = __VdlyVal__tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem__v5;
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem[6U] 
            = __VdlyVal__tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem__v6;
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem[7U] 
            = __VdlyVal__tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem__v7;
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem[8U] 
            = __VdlyVal__tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem__v8;
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem[9U] 
            = __VdlyVal__tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem__v9;
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem[10U] 
            = __VdlyVal__tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem__v10;
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem[11U] 
            = __VdlyVal__tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem__v11;
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem[12U] 
            = __VdlyVal__tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem__v12;
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem[13U] 
            = __VdlyVal__tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem__v13;
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem[14U] 
            = __VdlyVal__tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem__v14;
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem[15U] 
            = __VdlyVal__tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem__v15;
    }
    if (__VdlySet__tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem__v16) {
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem[0U] = 0U;
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem[1U] = 0U;
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem[2U] = 0U;
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem[3U] = 0U;
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem[4U] = 0U;
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem[5U] = 0U;
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem[6U] = 0U;
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem[7U] = 0U;
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem[8U] = 0U;
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem[9U] = 0U;
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem[10U] = 0U;
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem[11U] = 0U;
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem[12U] = 0U;
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem[13U] = 0U;
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem[14U] = 0U;
        vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__w_mem_inst__DOT__w_mem[15U] = 0U;
    }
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
    vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__digest_valid_we = 0U;
    vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__digest_valid_new = 0U;
    vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__sha256_ctrl_new = 0U;
    vlSelfRef.tb_sha256_public__DOT__dut__DOT__core__DOT__sha256_ctrl_we = 0U;
    tb_sha256_public__DOT__dut__DOT__core__DOT__t_ctr_inc = 0U;
    tb_sha256_public__DOT__dut__DOT__core__DOT__t_ctr_rst = 0U;
    tb_sha256_public__DOT__dut__DOT__core__DOT__digest_update = 0U;
    tb_sha256_public__DOT__dut__DOT__core__DOT__digest_init = 0U;
    tb_sha256_public__DOT__dut__DOT__core__DOT__first_block = 0U;
    tb_sha256_public__DOT__dut__DOT__core__DOT__state_update = 0U;
    tb_sha256_public__DOT__dut__DOT__core__DOT__state_init = 0U;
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

void Vtb_sha256_public___024root___timing_ready(Vtb_sha256_public___024root* vlSelf) {
    VL_DEBUG_IF(VL_DBG_MSGF("+    Vtb_sha256_public___024root___timing_ready\n"); );
    Vtb_sha256_public__Syms* const __restrict vlSymsp VL_ATTR_UNUSED = vlSelf->vlSymsp;
    auto& vlSelfRef = std::ref(*vlSelf).get();
    // Body
    if ((1ULL & vlSelfRef.__VactTriggered[0U])) {
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready("@(posedge tb_sha256_public.clk)");
    }
    if ((8ULL & vlSelfRef.__VactTriggered[0U])) {
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready("@(negedge tb_sha256_public.clk)");
    }
}

void Vtb_sha256_public___024root___timing_resume(Vtb_sha256_public___024root* vlSelf) {
    VL_DEBUG_IF(VL_DBG_MSGF("+    Vtb_sha256_public___024root___timing_resume\n"); );
    Vtb_sha256_public__Syms* const __restrict vlSymsp VL_ATTR_UNUSED = vlSelf->vlSymsp;
    auto& vlSelfRef = std::ref(*vlSelf).get();
    // Body
    vlSelfRef.__VtrigSched_h8ad51a32__0.moveToResumeQueue(
                                                          "@(posedge tb_sha256_public.clk)");
    vlSelfRef.__VtrigSched_h8ad519f3__0.moveToResumeQueue(
                                                          "@(negedge tb_sha256_public.clk)");
    vlSelfRef.__VtrigSched_h8ad51a32__0.resume("@(posedge tb_sha256_public.clk)");
    vlSelfRef.__VtrigSched_h8ad519f3__0.resume("@(negedge tb_sha256_public.clk)");
    if ((4ULL & vlSelfRef.__VactTriggered[0U])) {
        vlSelfRef.__VdlySched.resume();
    }
}

void Vtb_sha256_public___024root___trigger_orInto__act_vec_vec(VlUnpacked<QData/*63:0*/, 1> &out, const VlUnpacked<QData/*63:0*/, 1> &in) {
    VL_DEBUG_IF(VL_DBG_MSGF("+    Vtb_sha256_public___024root___trigger_orInto__act_vec_vec\n"); );
    // Locals
    IData/*31:0*/ n;
    // Body
    n = 0U;
    do {
        out[n] = (out[n] | in[n]);
        n = ((IData)(1U) + n);
    } while ((0U >= n));
}

#ifdef VL_DEBUG
VL_ATTR_COLD void Vtb_sha256_public___024root___dump_triggers__act(const VlUnpacked<QData/*63:0*/, 1> &triggers, const std::string &tag);
#endif  // VL_DEBUG

bool Vtb_sha256_public___024root___eval_phase__act(Vtb_sha256_public___024root* vlSelf) {
    VL_DEBUG_IF(VL_DBG_MSGF("+    Vtb_sha256_public___024root___eval_phase__act\n"); );
    Vtb_sha256_public__Syms* const __restrict vlSymsp VL_ATTR_UNUSED = vlSelf->vlSymsp;
    auto& vlSelfRef = std::ref(*vlSelf).get();
    // Locals
    CData/*0:0*/ __VactExecute;
    // Body
    {
        // Inlined CFunc: _eval_triggers_vec__act
        vlSelfRef.__VactTriggered[0U] = (QData)((IData)(
                                                        (((((~ (IData)(vlSelfRef.tb_sha256_public__DOT__clk)) 
                                                            & (IData)(vlSelfRef.__Vtrigprevexpr___TOP__tb_sha256_public__DOT__clk__0)) 
                                                           << 3U) 
                                                          | (vlSelfRef.__VdlySched.awaitingCurrentTime() 
                                                             << 2U)) 
                                                         | ((((~ (IData)(vlSelfRef.tb_sha256_public__DOT__reset_n)) 
                                                              & (IData)(vlSelfRef.__Vtrigprevexpr___TOP__tb_sha256_public__DOT__reset_n__0)) 
                                                             << 1U) 
                                                            | ((IData)(vlSelfRef.tb_sha256_public__DOT__clk) 
                                                               & (~ (IData)(vlSelfRef.__Vtrigprevexpr___TOP__tb_sha256_public__DOT__clk__0)))))));
        vlSelfRef.__Vtrigprevexpr___TOP__tb_sha256_public__DOT__clk__0 
            = vlSelfRef.tb_sha256_public__DOT__clk;
        vlSelfRef.__Vtrigprevexpr___TOP__tb_sha256_public__DOT__reset_n__0 
            = vlSelfRef.tb_sha256_public__DOT__reset_n;
    }
    Vtb_sha256_public___024root___timing_ready(vlSelf);
    Vtb_sha256_public___024root___trigger_orInto__act_vec_vec(vlSelfRef.__VactTriggered, vlSelfRef.__VactTriggeredAcc);
#ifdef VL_DEBUG
    if (VL_UNLIKELY(vlSymsp->_vm_contextp__->debug())) {
        Vtb_sha256_public___024root___dump_triggers__act(vlSelfRef.__VactTriggered, "act"s);
    }
#endif
    Vtb_sha256_public___024root___trigger_orInto__act_vec_vec(vlSelfRef.__VnbaTriggered, vlSelfRef.__VactTriggered);
    __VactExecute = Vtb_sha256_public___024root___trigger_anySet__act(vlSelfRef.__VactTriggered);
    if (__VactExecute) {
        vlSelfRef.__VactTriggeredAcc.fill(0ULL);
        Vtb_sha256_public___024root___timing_resume(vlSelf);
        {
            // Inlined CFunc: _eval_act
            if ((0x000000000000000dULL & vlSelfRef.__VactTriggered[0U])) {
                {
                    // Inlined CFunc: _act_comb__TOP__0
                    vlSelfRef.tb_sha256_public__DOT__dut__DOT__block_we = 0U;
                    vlSelfRef.tb_sha256_public__DOT__dut__DOT__mode_we = 0U;
                    vlSelfRef.tb_sha256_public__DOT__dut__DOT__mode_new = 0U;
                    vlSelfRef.tb_sha256_public__DOT__dut__DOT__next_new = 0U;
                    vlSelfRef.tb_sha256_public__DOT__dut__DOT__init_new = 0U;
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
                                    [(7U & ((IData)(7U) 
                                            - ((IData)(vlSelfRef.tb_sha256_public__DOT__address) 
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
                                                   << 1U) 
                                                  | (IData)(vlSelfRef.tb_sha256_public__DOT__dut__DOT__init_reg)));
                            } else if ((9U == (IData)(vlSelfRef.tb_sha256_public__DOT__address))) {
                                vlSelfRef.tb_sha256_public__DOT__dut__DOT__tmp_read_data 
                                    = (((IData)(vlSelfRef.tb_sha256_public__DOT__dut__DOT__digest_valid_reg) 
                                        << 1U) | (IData)(vlSelfRef.tb_sha256_public__DOT__dut__DOT__ready_reg));
                            }
                        }
                    }
                }
            }
        }
    }
    return (__VactExecute);
}

bool Vtb_sha256_public___024root___eval_phase__inact(Vtb_sha256_public___024root* vlSelf) {
    VL_DEBUG_IF(VL_DBG_MSGF("+    Vtb_sha256_public___024root___eval_phase__inact\n"); );
    Vtb_sha256_public__Syms* const __restrict vlSymsp VL_ATTR_UNUSED = vlSelf->vlSymsp;
    auto& vlSelfRef = std::ref(*vlSelf).get();
    // Locals
    CData/*0:0*/ __VinactExecute;
    // Body
    __VinactExecute = vlSelfRef.__VdlySched.awaitingZeroDelay();
    if (__VinactExecute) {
        VL_FATAL_MT("/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 3, "", "ZERODLY: Design Verilated with '--no-sched-zero-delay', but #0 delay executed at runtime");
    }
    return (__VinactExecute);
}

void Vtb_sha256_public___024root___trigger_clear__act(VlUnpacked<QData/*63:0*/, 1> &out) {
    VL_DEBUG_IF(VL_DBG_MSGF("+    Vtb_sha256_public___024root___trigger_clear__act\n"); );
    // Locals
    IData/*31:0*/ n;
    // Body
    n = 0U;
    do {
        out[n] = 0ULL;
        n = ((IData)(1U) + n);
    } while ((1U > n));
}

bool Vtb_sha256_public___024root___eval_phase__nba(Vtb_sha256_public___024root* vlSelf) {
    VL_DEBUG_IF(VL_DBG_MSGF("+    Vtb_sha256_public___024root___eval_phase__nba\n"); );
    Vtb_sha256_public__Syms* const __restrict vlSymsp VL_ATTR_UNUSED = vlSelf->vlSymsp;
    auto& vlSelfRef = std::ref(*vlSelf).get();
    // Locals
    CData/*0:0*/ __VnbaExecute;
    // Body
    __VnbaExecute = Vtb_sha256_public___024root___trigger_anySet__act(vlSelfRef.__VnbaTriggered);
    if (__VnbaExecute) {
        {
            // Inlined CFunc: _eval_nba
            if ((3ULL & vlSelfRef.__VnbaTriggered[0U])) {
                Vtb_sha256_public___024root___nba_sequent__TOP__0(vlSelf);
            }
            if ((0x000000000000000dULL & vlSelfRef.__VnbaTriggered[0U])) {
                {
                    // Inlined CFunc: _nba_comb__TOP__0
                    vlSelfRef.tb_sha256_public__DOT__dut__DOT__block_we = 0U;
                    vlSelfRef.tb_sha256_public__DOT__dut__DOT__mode_we = 0U;
                    vlSelfRef.tb_sha256_public__DOT__dut__DOT__mode_new = 0U;
                    vlSelfRef.tb_sha256_public__DOT__dut__DOT__next_new = 0U;
                    vlSelfRef.tb_sha256_public__DOT__dut__DOT__init_new = 0U;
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
                    }
                }
            }
            if ((0x000000000000000fULL & vlSelfRef.__VnbaTriggered[0U])) {
                {
                    // Inlined CFunc: _nba_comb__TOP__1
                    vlSelfRef.tb_sha256_public__DOT__dut__DOT__tmp_read_data = 0U;
                    if (vlSelfRef.tb_sha256_public__DOT__cs) {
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
                                    [(7U & ((IData)(7U) 
                                            - ((IData)(vlSelfRef.tb_sha256_public__DOT__address) 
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
                                                   << 1U) 
                                                  | (IData)(vlSelfRef.tb_sha256_public__DOT__dut__DOT__init_reg)));
                            } else if ((9U == (IData)(vlSelfRef.tb_sha256_public__DOT__address))) {
                                vlSelfRef.tb_sha256_public__DOT__dut__DOT__tmp_read_data 
                                    = (((IData)(vlSelfRef.tb_sha256_public__DOT__dut__DOT__digest_valid_reg) 
                                        << 1U) | (IData)(vlSelfRef.tb_sha256_public__DOT__dut__DOT__ready_reg));
                            }
                        }
                    }
                }
            }
        }
        Vtb_sha256_public___024root___trigger_clear__act(vlSelfRef.__VnbaTriggered);
    }
    return (__VnbaExecute);
}

void Vtb_sha256_public___024root___eval(Vtb_sha256_public___024root* vlSelf) {
    VL_DEBUG_IF(VL_DBG_MSGF("+    Vtb_sha256_public___024root___eval\n"); );
    Vtb_sha256_public__Syms* const __restrict vlSymsp VL_ATTR_UNUSED = vlSelf->vlSymsp;
    auto& vlSelfRef = std::ref(*vlSelf).get();
    // Locals
    IData/*31:0*/ __VnbaIterCount;
    // Body
    __VnbaIterCount = 0U;
    do {
        if (VL_UNLIKELY(((0x00002710U < __VnbaIterCount)))) {
#ifdef VL_DEBUG
            Vtb_sha256_public___024root___dump_triggers__act(vlSelfRef.__VnbaTriggered, "nba"s);
#endif
            VL_FATAL_MT("/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 3, "", "DIDNOTCONVERGE: NBA region did not converge after '--converge-limit' of 10000 tries");
        }
        __VnbaIterCount = ((IData)(1U) + __VnbaIterCount);
        vlSelfRef.__VinactIterCount = 0U;
        do {
            if (VL_UNLIKELY(((0x00002710U < vlSelfRef.__VinactIterCount)))) {
                VL_FATAL_MT("/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 3, "", "DIDNOTCONVERGE: Inactive region did not converge after '--converge-limit' of 10000 tries");
            }
            vlSelfRef.__VinactIterCount = ((IData)(1U) 
                                           + vlSelfRef.__VinactIterCount);
            vlSelfRef.__VactIterCount = 0U;
            do {
                if (VL_UNLIKELY(((0x00002710U < vlSelfRef.__VactIterCount)))) {
#ifdef VL_DEBUG
                    Vtb_sha256_public___024root___dump_triggers__act(vlSelfRef.__VactTriggered, "act"s);
#endif
                    VL_FATAL_MT("/mnt/d/Cadence_projects/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/verification/tb_sha256_public.sv", 3, "", "DIDNOTCONVERGE: Active region did not converge after '--converge-limit' of 10000 tries");
                }
                vlSelfRef.__VactIterCount = ((IData)(1U) 
                                             + vlSelfRef.__VactIterCount);
                vlSelfRef.__VactPhaseResult = Vtb_sha256_public___024root___eval_phase__act(vlSelf);
            } while (vlSelfRef.__VactPhaseResult);
            vlSelfRef.__VinactPhaseResult = Vtb_sha256_public___024root___eval_phase__inact(vlSelf);
        } while (vlSelfRef.__VinactPhaseResult);
        vlSelfRef.__VnbaPhaseResult = Vtb_sha256_public___024root___eval_phase__nba(vlSelf);
    } while (vlSelfRef.__VnbaPhaseResult);
}

void Vtb_sha256_public___024root____VbeforeTrig_h8ad51a32__0(Vtb_sha256_public___024root* vlSelf, const char* __VeventDescription) {
    VL_DEBUG_IF(VL_DBG_MSGF("+    Vtb_sha256_public___024root____VbeforeTrig_h8ad51a32__0\n"); );
    Vtb_sha256_public__Syms* const __restrict vlSymsp VL_ATTR_UNUSED = vlSelf->vlSymsp;
    auto& vlSelfRef = std::ref(*vlSelf).get();
    // Locals
    VlUnpacked<QData/*63:0*/, 1> __VTmp;
    // Body
    __VTmp[0U] = (QData)((IData)(((((~ (IData)(vlSelfRef.tb_sha256_public__DOT__clk)) 
                                    & (IData)(vlSelfRef.__Vtrigprevexpr___TOP__tb_sha256_public__DOT__clk__0)) 
                                   << 3U) | ((IData)(vlSelfRef.tb_sha256_public__DOT__clk) 
                                             & (~ (IData)(vlSelfRef.__Vtrigprevexpr___TOP__tb_sha256_public__DOT__clk__0))))));
    vlSelfRef.__Vtrigprevexpr___TOP__tb_sha256_public__DOT__clk__0 
        = vlSelfRef.tb_sha256_public__DOT__clk;
    if ((1ULL & __VTmp[0U])) {
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
    }
    if ((8ULL & __VTmp[0U])) {
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
    }
    vlSelfRef.__VactTriggeredAcc[0U] = (vlSelfRef.__VactTriggeredAcc[0U] 
                                        | __VTmp[0U]);
}

void Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0(Vtb_sha256_public___024root* vlSelf, const char* __VeventDescription) {
    VL_DEBUG_IF(VL_DBG_MSGF("+    Vtb_sha256_public___024root____VbeforeTrig_h8ad519f3__0\n"); );
    Vtb_sha256_public__Syms* const __restrict vlSymsp VL_ATTR_UNUSED = vlSelf->vlSymsp;
    auto& vlSelfRef = std::ref(*vlSelf).get();
    // Locals
    VlUnpacked<QData/*63:0*/, 1> __VTmp;
    // Body
    __VTmp[0U] = (QData)((IData)(((((~ (IData)(vlSelfRef.tb_sha256_public__DOT__clk)) 
                                    & (IData)(vlSelfRef.__Vtrigprevexpr___TOP__tb_sha256_public__DOT__clk__0)) 
                                   << 3U) | ((IData)(vlSelfRef.tb_sha256_public__DOT__clk) 
                                             & (~ (IData)(vlSelfRef.__Vtrigprevexpr___TOP__tb_sha256_public__DOT__clk__0))))));
    vlSelfRef.__Vtrigprevexpr___TOP__tb_sha256_public__DOT__clk__0 
        = vlSelfRef.tb_sha256_public__DOT__clk;
    if ((1ULL & __VTmp[0U])) {
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad51a32__0.ready(__VeventDescription);
    }
    if ((8ULL & __VTmp[0U])) {
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
        vlSelfRef.__VtrigSched_h8ad519f3__0.ready(__VeventDescription);
    }
    vlSelfRef.__VactTriggeredAcc[0U] = (vlSelfRef.__VactTriggeredAcc[0U] 
                                        | __VTmp[0U]);
}

#ifdef VL_DEBUG
void Vtb_sha256_public___024root___eval_debug_assertions(Vtb_sha256_public___024root* vlSelf) {
    VL_DEBUG_IF(VL_DBG_MSGF("+    Vtb_sha256_public___024root___eval_debug_assertions\n"); );
    Vtb_sha256_public__Syms* const __restrict vlSymsp VL_ATTR_UNUSED = vlSelf->vlSymsp;
    auto& vlSelfRef = std::ref(*vlSelf).get();
}
#endif  // VL_DEBUG
