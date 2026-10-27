// Verilated -*- C++ -*-
// DESCRIPTION: Verilator output: Model implementation (design independent parts)

#include "Vtb_sha256_public__pch.h"

//============================================================
// Constructors

Vtb_sha256_public::Vtb_sha256_public(VerilatedContext* _vcontextp__, const char* _vcname__)
    : VerilatedModel{*_vcontextp__}
    , vlSymsp{new Vtb_sha256_public__Syms(contextp(), _vcname__, this)}
    , rootp{&(vlSymsp->TOP)}
{
    // Register model with the context
    contextp()->addModel(this);
}

Vtb_sha256_public::Vtb_sha256_public(const char* _vcname__)
    : Vtb_sha256_public(Verilated::threadContextp(), _vcname__)
{
}

//============================================================
// Destructor

Vtb_sha256_public::~Vtb_sha256_public() {
    delete vlSymsp;
}

//============================================================
// Evaluation function

#ifdef VL_DEBUG
void Vtb_sha256_public___024root___eval_debug_assertions(Vtb_sha256_public___024root* vlSelf);
#endif  // VL_DEBUG
void Vtb_sha256_public___024root___eval_static(Vtb_sha256_public___024root* vlSelf);
void Vtb_sha256_public___024root___eval_initial(Vtb_sha256_public___024root* vlSelf);
void Vtb_sha256_public___024root___eval_settle(Vtb_sha256_public___024root* vlSelf);
void Vtb_sha256_public___024root___eval(Vtb_sha256_public___024root* vlSelf);

void Vtb_sha256_public::eval_step() {
    VL_DEBUG_IF(VL_DBG_MSGF("+++++TOP Evaluate Vtb_sha256_public::eval_step\n"); );
#ifdef VL_DEBUG
    // Debug assertions
    Vtb_sha256_public___024root___eval_debug_assertions(&(vlSymsp->TOP));
#endif  // VL_DEBUG
    vlSymsp->__Vm_deleter.deleteAll();
    if (VL_UNLIKELY(!vlSymsp->__Vm_didInit)) {
        VL_DEBUG_IF(VL_DBG_MSGF("+ Initial\n"););
        Vtb_sha256_public___024root___eval_static(&(vlSymsp->TOP));
        Vtb_sha256_public___024root___eval_initial(&(vlSymsp->TOP));
        Vtb_sha256_public___024root___eval_settle(&(vlSymsp->TOP));
        vlSymsp->__Vm_didInit = true;
    }
    VL_DEBUG_IF(VL_DBG_MSGF("+ Eval\n"););
    Vtb_sha256_public___024root___eval(&(vlSymsp->TOP));
    // Evaluate cleanup
    Verilated::endOfEval(vlSymsp->__Vm_evalMsgQp);
}

//============================================================
// Events and timing
bool Vtb_sha256_public::eventsPending() { return !vlSymsp->TOP.__VdlySched.empty() && !contextp()->gotFinish(); }

uint64_t Vtb_sha256_public::nextTimeSlot() { return vlSymsp->TOP.__VdlySched.nextTimeSlot(); }

//============================================================
// Utilities

const char* Vtb_sha256_public::name() const {
    return vlSymsp->name();
}

//============================================================
// Invoke final blocks

void Vtb_sha256_public___024root___eval_final(Vtb_sha256_public___024root* vlSelf);

VL_ATTR_COLD void Vtb_sha256_public::final() {
    contextp()->executingFinal(true);
    Vtb_sha256_public___024root___eval_final(&(vlSymsp->TOP));
    contextp()->executingFinal(false);
}

//============================================================
// Implementations of abstract methods from VerilatedModel

const char* Vtb_sha256_public::hierName() const { return vlSymsp->name(); }
const char* Vtb_sha256_public::modelName() const { return "Vtb_sha256_public"; }
unsigned Vtb_sha256_public::threads() const { return 1; }
void Vtb_sha256_public::prepareClone() const { contextp()->prepareClone(); }
void Vtb_sha256_public::atClone() const {
    contextp()->threadPoolpOnClone();
}
