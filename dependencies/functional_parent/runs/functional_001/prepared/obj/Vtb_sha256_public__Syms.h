// Verilated -*- C++ -*-
// DESCRIPTION: Verilator output: Symbol table internal header
//
// Internal details; most calling programs do not need this header,
// unless using verilator public meta comments.

#ifndef VERILATED_VTB_SHA256_PUBLIC__SYMS_H_
#define VERILATED_VTB_SHA256_PUBLIC__SYMS_H_  // guard

#include "verilated.h"

// INCLUDE MODEL CLASS

#include "Vtb_sha256_public.h"

// INCLUDE MODULE CLASSES
#include "Vtb_sha256_public___024root.h"

// SYMS CLASS (contains all model state)
class alignas(VL_CACHE_LINE_BYTES) Vtb_sha256_public__Syms final : public VerilatedSyms {
  public:
    // INTERNAL STATE
    Vtb_sha256_public* const __Vm_modelp;
    VlDeleter __Vm_deleter;
    bool __Vm_didInit = false;

    // MODULE INSTANCE STATE
    Vtb_sha256_public___024root    TOP;

    // CONSTRUCTORS
    Vtb_sha256_public__Syms(VerilatedContext* contextp, const char* namep, Vtb_sha256_public* modelp);
    ~Vtb_sha256_public__Syms();

    // METHODS
    const char* name() const { return TOP.vlNamep; }
};

#endif  // guard
