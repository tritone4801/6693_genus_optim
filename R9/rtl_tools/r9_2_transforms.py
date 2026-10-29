"""Bounded R9.2 combinational rewrites of the pinned SHA224/SHA256 sources.

These routines introduce no state, assumptions, or proof exemptions. Every
replacement requires one exact source anchor. Simulation and native admission
are separate consumers of the generated four-file implementation.
"""
from __future__ import annotations


def _once(text: str, old: str, new: str) -> str:
    count=text.count(old)
    if count!=1:
        raise ValueError(f'R9.2 expected one source anchor, found {count}: {old[:80]}')
    return text.replace(old,new,1)


def _round(core: str, impl: str, boolean: str) -> str:
    if impl=='native':return core
    if impl not in {'csa_t1','csa_fused'}:raise ValueError('Unknown R9.2 round implementation')
    ch=('g_reg ^ (e_reg & (f_reg ^ g_reg))' if boolean=='factored'
        else '(e_reg & f_reg) ^ ((~e_reg) & g_reg)')
    maj=('(a_reg & b_reg) | (c_reg & (a_reg | b_reg))' if boolean=='factored'
         else '(a_reg & b_reg) ^ (a_reg & c_reg) ^ (b_reg & c_reg)')
    declarations="""
  // R9.2: combinational modular-2^32 carry-save representation; no state.
  wire [31 : 0] round_sum1;
  wire [31 : 0] round_ch;
  wire [31 : 0] round_sum0;
  wire [31 : 0] round_maj;
  wire [31 : 0] round_t1_s0;
  wire [31 : 0] round_t1_c0;
  wire [31 : 0] round_t1_s1;
  wire [31 : 0] round_t1_c1;
  wire [31 : 0] round_t1_sum;
  wire [31 : 0] round_t1_majority;
  wire [31 : 0] round_t1_carry;

  assign round_sum1 = {e_reg[5 : 0], e_reg[31 : 6]} ^
                      {e_reg[10 : 0], e_reg[31 : 11]} ^
                      {e_reg[24 : 0], e_reg[31 : 25]};
  assign round_ch = CH_EXPRESSION;
  assign round_sum0 = {a_reg[1 : 0], a_reg[31 : 2]} ^
                      {a_reg[12 : 0], a_reg[31 : 13]} ^
                      {a_reg[21 : 0], a_reg[31 : 22]};
  assign round_maj = MAJ_EXPRESSION;
  assign round_t1_s0 = h_reg ^ round_sum1 ^ round_ch;
  assign round_t1_c0 = ((h_reg & round_sum1) | (h_reg & round_ch) |
                        (round_sum1 & round_ch)) << 1;
  assign round_t1_s1 = round_t1_s0 ^ round_t1_c0 ^ w_data;
  assign round_t1_c1 = ((round_t1_s0 & round_t1_c0) | (round_t1_s0 & w_data) |
                        (round_t1_c0 & w_data)) << 1;
  assign round_t1_sum = round_t1_s1 ^ round_t1_c1 ^ k_data;
  assign round_t1_majority = (round_t1_s1 & round_t1_c1) |
                             (round_t1_s1 & k_data) | (round_t1_c1 & k_data);
  assign round_t1_carry = {round_t1_majority[30 : 0], 1'b0};
""".replace('CH_EXPRESSION',ch).replace('MAJ_EXPRESSION',maj)
    if impl=='csa_fused':
        declarations+="""
  wire [31 : 0] round_a_s0;
  wire [31 : 0] round_a_c0;
  wire [31 : 0] round_a_sum;
  wire [31 : 0] round_a_carry;
  wire [31 : 0] round_e_sum;
  wire [31 : 0] round_e_carry;
  assign round_a_s0 = round_t1_sum ^ round_t1_carry ^ round_sum0;
  assign round_a_c0 = ((round_t1_sum & round_t1_carry) |
                       (round_t1_sum & round_sum0) |
                       (round_t1_carry & round_sum0)) << 1;
  assign round_a_sum = round_a_s0 ^ round_a_c0 ^ round_maj;
  assign round_a_carry = ((round_a_s0 & round_a_c0) | (round_a_s0 & round_maj) |
                          (round_a_c0 & round_maj)) << 1;
  assign round_e_sum = d_reg ^ round_t1_sum ^ round_t1_carry;
  assign round_e_carry = ((d_reg & round_t1_sum) | (d_reg & round_t1_carry) |
                          (round_t1_sum & round_t1_carry)) << 1;
"""
        core=_once(core,'a_new  = t1 + t2;','a_new  = round_a_sum + round_a_carry;')
        core=_once(core,'e_new  = d_reg + t1;','e_new  = round_e_sum + round_e_carry;')
    core=_once(core,'  wire [31 : 0] w_data;','  wire [31 : 0] w_data;\n'+declarations)
    return _once(core,'t1 = h_reg + sum1 + ch + w_data + k_data;',
                 't1 = round_t1_sum + round_t1_carry;')


def _fixed_reads(indent='                '):
    values=[('ADDR_NAME0','CORE_NAME0'),('ADDR_NAME1','CORE_NAME1'),
            ('ADDR_VERSION','CORE_VERSION'),('ADDR_CTRL',"{29'h0, mode_reg, next_reg, init_reg}"),
            ('ADDR_STATUS',"{30'h0, digest_valid_reg, ready_reg}")]
    values += [(f"8'h{16+i:02x}",f'block_reg[{i:02d}]') for i in range(16)]
    values += [(f"8'h{32+i:02x}",f'digest_reg[{255-32*i} : {224-32*i}]') for i in range(8)]
    return '\n'.join(f'{indent}{address}: tmp_read_data = {value};' for address,value in values)


def _api(body: str, block_write: str) -> str:
    return """  always @*
    begin : api_logic
      init_new      = 0;
      next_new      = 0;
      mode_new      = 0;
      mode_we       = 0;
      block_we      = 0;
      tmp_read_data = 32'h0;
      tmp_error     = 0;
      if (cs)
        begin
          if (we)
            begin
              if (address == ADDR_CTRL)
                begin
                  init_new = write_data[CTRL_INIT_BIT];
                  next_new = write_data[CTRL_NEXT_BIT];
                  mode_new = write_data[CTRL_MODE_BIT];
                  mode_we  = 1;
                end
BLOCK_WRITE
            end
          else
            begin
READ_BODY
            end
        end
    end // addr_decoder""".replace('BLOCK_WRITE',block_write).replace('READ_BODY',body)


def _wrapper(wrapper: str, impl: str) -> str:
    if impl=='native':return wrapper
    if impl not in {'flat','banked','onehot'}:raise ValueError('Unknown R9.2 wrapper implementation')
    start='  always @*\n    begin : api_logic\n'
    end='    end // addr_decoder'
    if wrapper.count(start)!=1 or wrapper.count(end)!=1:
        raise ValueError('R9.2 wrapper API source anchor changed')
    original=wrapper[wrapper.index(start):wrapper.index(end)+len(end)]
    if impl=='flat':
        body='              case (address)\n'+_fixed_reads()+"\n                default: tmp_read_data = 32'h0;\n              endcase"
        writes="              case (address)\n"+''.join(f"                8'h{16+i:02x}: block_we = 1;\n" for i in range(16))+"                default: block_we = 0;\n              endcase"
    elif impl=='banked':
        body="""              case (address[7 : 4])
                4'h0:
                  begin
                    case (address[3 : 0])
                      4'h0: tmp_read_data = CORE_NAME0;
                      4'h1: tmp_read_data = CORE_NAME1;
                      4'h2: tmp_read_data = CORE_VERSION;
                      4'h8: tmp_read_data = {29'h0, mode_reg, next_reg, init_reg};
                      4'h9: tmp_read_data = {30'h0, digest_valid_reg, ready_reg};
                      default: tmp_read_data = 32'h0;
                    endcase
                  end
                4'h1: tmp_read_data = block_reg[address[3 : 0]];
                4'h2:
                  begin
                    if (!address[3])
                      begin
                        case (address[2 : 0])
"""+''.join(f"                          3'd{i}: tmp_read_data = digest_reg[{255-32*i} : {224-32*i}];\n" for i in range(8))+"""                          default: tmp_read_data = 32'h0;
                        endcase
                      end
                  end
                default: tmp_read_data = 32'h0;
              endcase"""
        writes="              if (address[7 : 4] == 4'h1)\n                block_we = 1;"
    else:
        decode="\n  // R9.2: one shared block-address decode drives read and per-word write.\n  wire [15 : 0] wrapper_block_decode;\n  wire [15 : 0] wrapper_block_write;\n"
        for i in range(16):
            decode+=f"  assign wrapper_block_decode[{i}] = (address == 8'h{16+i:02x});\n"
        decode+="  assign wrapper_block_write = {16{cs & we}} & wrapper_block_decode;\n"
        wrapper=_once(wrapper,'  reg            tmp_error;','  reg            tmp_error;\n'+decode)
        wrapper=_once(wrapper,'          if (block_we)\n            block_reg[address[3 : 0]] <= write_data;',
                      '          for (i = 0; i < 16; i = i + 1)\n            if (wrapper_block_write[i])\n              block_reg[i] <= write_data;')
        terms=[f"({{32{{wrapper_block_decode[{i}]}}}} & block_reg[{i:02d}])" for i in range(16)]
        terms += [f"({{32{{address == 8'h{32+i:02x}}}}} & digest_reg[{255-32*i} : {224-32*i}])" for i in range(8)]
        terms += [f"({{32{{address == {a}}}}} & {v})" for a,v in [('ADDR_NAME0','CORE_NAME0'),('ADDR_NAME1','CORE_NAME1'),('ADDR_VERSION','CORE_VERSION'),('ADDR_CTRL',"{29'h0, mode_reg, next_reg, init_reg}"),('ADDR_STATUS',"{30'h0, digest_valid_reg, ready_reg}")]]
        body='              tmp_read_data = '+' |\n                              '.join(terms)+';'
        writes='              block_we = |wrapper_block_decode;'
    # The API span still exists unchanged after independent onehot declarations.
    return _once(wrapper,original,_api(body,writes))


def apply(sources: dict[str,str], opts: dict[str,str]) -> dict[str,str]:
    result=dict(sources)
    if opts.get('round_impl','native')!='native' and opts.get('t1_add','native')=='balanced':
        raise ValueError('R9.2 round implementation conflicts with t1_add=balanced')
    result['sha256_core.v']=_round(result['sha256_core.v'],opts.get('round_impl','native'),opts['boolean'])
    result['sha256.v']=_wrapper(result['sha256.v'],opts.get('wrapper_impl','native'))
    return result
