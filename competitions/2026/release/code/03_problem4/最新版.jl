# q4_effective_heat_capacity_model.jl
# 2026 CUMCM A题 问题4：均匀径向收缩 + 热质耦合 + “双密度/有效体积热容”模型
#
# 核心思想
# -----------------------------------------------------------------------------
# 1) 水分守恒使用真实干物质密度 rho_d：
#      rho_d (∂t + v·∇)Y = ∇·(rho_d D∇Y)
#      ∂t rho_d + ∇·(rho_d v) = 0
#
#    对均匀径向收缩 r = ξ R(t), v = (Rdot/R) r，且圆柱长度不变时，
#      rho_d(t)/rho_d(0) = [R(0)/R(t)]^2
#    rho_d 在横截面上均匀，因此在随动坐标 ξ 中水分方程化为
#      ∂Y/∂t|ξ = (1/(R^2 ξ)) ∂ξ [ ξ D(Y,T) ∂ξY ]
#
# 2) 附录4中的 rho_eq(Y)=760+90Y 不再承担质量连续性，而仅与 cp(Y)
#    组成经验“有效体积热容” Cveff(Y)=rho_eq(Y)cp(Y)：
#      Cveff(Y) (∂t + v·∇)T = ∇·[k(Y)∇T]
#    在随动坐标 ξ 中：
#      Cveff(Y) ∂T/∂t|ξ = (1/(R^2 ξ)) ∂ξ [ ξ k(Y) ∂ξT ]
#
#    注意：这里绝不离散 d[V*Cveff*T]/dt，而只离散 Cveff*dT/dt。
#    因而纯几何收缩不会凭空产生“压缩升温”。
#
# 3) 表面 Robin 边界（物理半径 r=R(t)）：
#      -D ∂Y/∂r = hm (Ys-Yenv)
#      -k ∂T/∂r = h  (Ts-Tenv)
#    数值上采用“半个最外层单元的内部扩散/导热阻力 + 外部对流阻力”串联。
#
# 4) 附录4扩散系数必须按原式读取：
#      D = 4.2e-4 * exp(-0.30/Y) * exp(-3850/T)
#    不是 exp(-0.30*Y)。T 以 K 代入。
#
# 数值方法
# -----------------------------------------------------------------------------
# - ξ∈[0,1] 固定随动有限体积网格，物理网格 r=ξR(t) 自动随附件2移动。
# - N=1600 径向单元；主时间步 dt=1 s。
# - 第一步 Backward Euler，之后 BDF2；空间全隐式；非线性用 Picard 迭代。
# - 内部面扩散系数/热导率用调和平均。
# - 自动做网格/时间步收敛检查。
# - 生成时间-半径热力图，以及“水分/温度/干物质密度”三联二维收缩圆盘 GIF。
# - 未给 rho_d0 时，干密度动画严格显示 rho_d/rho_d0；不为作图偷偷引入绝对密度。
# - 所有输入与输出均限定在用户指定目录 ROOT。

import Pkg

const ROOT = raw"D:\university_learning\数学建模\2026CUMCM\A题\密度修正模型"
mkpath(ROOT)
Pkg.activate(ROOT)

for p in ["XLSX", "DataFrames", "CSV", "Plots"]
    if Base.find_package(p) === nothing
        Pkg.add(p)
    end
end

using XLSX
using DataFrames
using CSV
using LinearAlgebra
using Printf
using Statistics
using Plots

# ============================== 可调参数 ==============================
const N_MAIN = 1600
const DT_MAIN = 1.0               # s
const SAVE_DT = 60.0              # s
const TMAX = 259200.0             # s = 72 h，附件2覆盖到此处
const L_CYL = 0.25                # m，假定轴向长度不收缩
const H_CONV = 25.0               # W/(m^2 K)，沿用附录2
const HM_CONV = 8.0e-7            # m/s，沿用附录2
const Y0 = 2.55                   # kg/kg，干基含水率
const T0K = 28.0 + 273.15         # K
const Y_TARGET = 0.15             # kg/kg
const PICARD_TOL = 1.0e-10
const PICARD_MAXITER = 40
const RUN_CONVERGENCE_CHECK = true
const WRITE_CANONICAL_RESULT4 = true  # 同时写 result4.xlsx，便于直接交题目模板

# ============================== 可视化参数 ==============================
# 下面的可视化不会改变 PDE 求解，只读取主计算每 60 s 保存一次的状态。
const MAKE_VISUALIZATIONS = true
const VIZ_RADIAL_POINTS = 401        # 时间-半径热力图的径向采样点数
const GIF_GRID_N = 161               # 圆盘动画每帧的二维像素网格数
const GIF_MAX_FRAMES = 120           # 最多动画帧数，自动从 60 s 输出中等间隔抽帧
const GIF_FPS = 10

# 干物质密度的绝对初值并不是本 PDE 闭合所必需的。
# 可视化默认画 rho_d/rho_d0，因此不会偷偷引入新的密度假设。
# 如果确实希望画 kg_dry/m^3，可把模式改成 :user，并给 RHO_D0_USER 一个测量/给定值。
# :equivalent_initial 仅是一个可选校准：rho_d0 = rho_eq(Y0)/(1+Y0)，会额外假设
# “t=0 时附录4经验 rho_eq 可近似当作真实湿物料总体密度”，默认不采用。
const DRY_DENSITY_MODE = :relative   # :relative | :user | :equivalent_initial
const RHO_D0_USER = 280.0            # kg_dry/m^3；仅 DRY_DENSITY_MODE=:user 时使用

# ============================== 输入文件 ==============================
function find_existing(root::AbstractString, names::Vector{String})
    for name in names
        p = joinpath(root, name)
        isfile(p) && return p
    end
    error("在目录 $root 中找不到输入文件；候选名：$(join(names, ", "))")
end

const ENV_FILE = find_existing(ROOT, ["附件1.xlsx", "附件1(1).xlsx"])
const RAD_FILE = find_existing(ROOT, ["附件2.xlsx"])

function read_env(path::AbstractString)
    df = DataFrame(XLSX.readtable(path, "Sheet1"))
    t = Float64.(df[!, 1])
    Tc = Float64.(df[!, 2])
    Y = Float64.(df[!, 3])
    p = sortperm(t)
    return t[p], Tc[p], Y[p]
end

function read_radius(path::AbstractString)
    df = DataFrame(XLSX.readtable(path, "Sheet1"))
    t = Float64.(df[!, 1])
    Rm = 0.01 .* Float64.(df[!, 2])  # cm -> m
    p = sortperm(t)
    return t[p], Rm[p]
end

const ENV_T, ENV_TC, ENV_YDATA = read_env(ENV_FILE)
const RAD_T, RAD_R = read_radius(RAD_FILE)
const R0 = RAD_R[1]

# 线性插值；附件数据区间之外保持端点值。
@inline function lininterp(x::Vector{Float64}, y::Vector{Float64}, t::Float64)
    t <= x[1] && return y[1]
    t >= x[end] && return y[end]
    j = searchsortedlast(x, t)
    j = min(j, length(x)-1)
    α = (t-x[j])/(x[j+1]-x[j])
    return muladd(α, y[j+1]-y[j], y[j])
end

@inline function lininterp_slope(x::Vector{Float64}, y::Vector{Float64}, t::Float64)
    t >= x[end] && return 0.0
    j = t <= x[1] ? 1 : searchsortedlast(x, t)
    j = min(max(j,1), length(x)-1)
    return (y[j+1]-y[j])/(x[j+1]-x[j])
end

@inline radius(t) = lininterp(RAD_T, RAD_R, t)
@inline radius_dot(t) = lininterp_slope(RAD_T, RAD_R, t)
@inline env_TK(t) = lininterp(ENV_T, ENV_TC, t) + 273.15
@inline env_Y(t) = lininterp(ENV_T, ENV_YDATA, t)

# ============================== 附录4经验公式 ==============================
@inline rho_eq(Y) = 760.0 + 90.0*Y
@inline cp_fun(Y) = 1850.0 + 2150.0*Y/(Y+1.0)
@inline k_fun(Y) = 0.12 + 0.20*Y/(Y+1.0)

# 重要：附录4原式为 exp(-0.30/Y)，不是 exp(-0.30*Y)。
@inline function D_fun(Y, TK)
    Ys = max(Y, 1.0e-10)
    Ts = max(TK, 200.0)
    return 4.2e-4 * exp(-0.30/Ys) * exp(-3850.0/Ts)
end

@inline Cveff(Y) = rho_eq(Y) * cp_fun(Y)   # J/(m^3 K)

# 真实干物质密度由连续性方程确定到一个乘法常数：
#   rho_d(t) = rho_d0 * (R0/R(t))^2
# 因为均匀径向收缩且圆柱长度固定，rho_d 在当前横截面内空间均匀。
@inline dry_density_ratio(R) = (R0/R)^2

function dry_density_plot_info()
    if DRY_DENSITY_MODE == :relative
        return (absolute=false, rho0=NaN, label="rho_d / rho_d0")
    elseif DRY_DENSITY_MODE == :user
        RHO_D0_USER > 0 || error("RHO_D0_USER 必须 > 0")
        return (absolute=true, rho0=RHO_D0_USER, label="rho_d (kg_dry/m^3)")
    elseif DRY_DENSITY_MODE == :equivalent_initial
        rho0 = rho_eq(Y0)/(1.0+Y0)
        @warn "干密度动画采用可选校准 rho_d0=rho_eq(Y0)/(1+Y0)。这不是题目独立给出的真实干密度初值。" rho_d0=rho0
        return (absolute=true, rho0=rho0, label="rho_d (kg_dry/m^3, calibrated)")
    else
        error("未知 DRY_DENSITY_MODE=$DRY_DENSITY_MODE")
    end
end

@inline function hmean(a::Float64, b::Float64)
    s = a+b
    return s > 0.0 ? 2.0*a*b/s : 0.0
end

# ============================== 三对角 Thomas 求解 ==============================
function thomas_solve!(x, dl, d, du, rhs, cpv, dpv)
    n = length(d)
    cpv[1] = n > 1 ? du[1]/d[1] : 0.0
    dpv[1] = rhs[1]/d[1]
    @inbounds for i in 2:n
        den = d[i] - dl[i]*cpv[i-1]
        abs(den) < eps(Float64) && error("Thomas 求解器遇到近奇异主元，i=$i")
        cpv[i] = i < n ? du[i]/den : 0.0
        dpv[i] = (rhs[i]-dl[i]*dpv[i-1])/den
    end
    x[n] = dpv[n]
    @inbounds for i in n-1:-1:1
        x[i] = dpv[i]-cpv[i]*x[i+1]
    end
    return x
end

# ============================== Robin 表面状态 ==============================
# 最外单元中心到真实表面距离 δ=dr/2。
# 等效系数：
#   βm = 1/(δ/Ds + 1/hm)
#   βh = 1/(δ/ks + 1/h)
# 于是进入材料的通量为 β*(环境值-最外单元中心值)。
function surface_state(Yc, Tc, R, N, Yenv, Tenv)
    δ = R/(2N)
    Ys = Yc
    Ts = Tc
    for _ in 1:20
        ks = k_fun(Ys)
        βh = 1.0/(δ/ks + 1.0/H_CONV)
        Ts2 = Tc + (δ/ks)*βh*(Tenv-Tc)

        Ds = D_fun(Ys, Ts2)
        βm = 1.0/(δ/Ds + 1.0/HM_CONV)
        Ys2 = Yc + (δ/Ds)*βm*(Yenv-Yc)

        if abs(Ys2-Ys) < 1e-13 && abs(Ts2-Ts) < 1e-10
            Ys, Ts = Ys2, Ts2
            break
        end
        Ys, Ts = Ys2, Ts2
    end
    Ds = D_fun(Ys,Ts)
    ks = k_fun(Ys)
    βm = 1.0/(δ/Ds + 1.0/HM_CONV)
    βh = 1.0/(δ/ks + 1.0/H_CONV)
    return Ys, Ts, βm, βh
end

mutable struct Work
    Ynext::Vector{Float64}
    Tnext::Vector{Float64}
    oldY::Vector{Float64}
    oldT::Vector{Float64}
    coeff::Vector{Float64}
    dl::Vector{Float64}
    d::Vector{Float64}
    du::Vector{Float64}
    rhs::Vector{Float64}
    cpv::Vector{Float64}
    dpv::Vector{Float64}
end

function Work(N::Int)
    a() = zeros(Float64,N)
    Work(a(),a(),a(),a(),a(),a(),a(),a(),a(),a(),a())
end

# ============================== 单步 BE/BDF2 + Picard ==============================
function solve_step!(w::Work,
                     Ycur, Tcur, Yprev, Tprev,
                     Rnew, Tenv, Yenv, dt, N, firststep)
    Ynew, Tnew = w.Ynext, w.Tnext
    copyto!(Ynew,Ycur)
    copyto!(Tnew,Tcur)

    πL = π*L_CYL
    dr = Rnew/N
    fac = firststep ? 1.0 : 1.5
    lastYs = Ynew[end]
    lastTs = Tnew[end]

    for it in 1:PICARD_MAXITER
        copyto!(w.oldY,Ynew)
        copyto!(w.oldT,Tnew)

        # ------------------------------------------------------------------
        # 水分：dY/dt|ξ = div(D grad Y)
        # ------------------------------------------------------------------
        @inbounds for i in 1:N
            w.coeff[i] = D_fun(Ynew[i],Tnew[i])
        end
        Ys, Ts, βm, _ = surface_state(Ynew[end],Tnew[end],Rnew,N,Yenv,Tenv)
        lastYs, lastTs = Ys, Ts

        @inbounds for i in 1:N
            ξL = (i-1)/N
            ξR = i/N
            V = πL*Rnew^2*(ξR^2-ξL^2)
            gL = 0.0
            gR = 0.0

            if i > 1
                A = 2.0*πL*Rnew*ξL
                gL = A*hmean(w.coeff[i-1],w.coeff[i])/dr
            end
            if i < N
                A = 2.0*πL*Rnew*ξR
                gR = A*hmean(w.coeff[i],w.coeff[i+1])/dr
            else
                A = 2.0*πL*Rnew
                gR = A*βm
            end

            w.dl[i] = i > 1 ? -dt*gL/V : 0.0
            w.du[i] = i < N ? -dt*gR/V : 0.0
            w.d[i] = fac + dt*(gL+gR)/V

            r = firststep ? Ycur[i] : (2.0*Ycur[i]-0.5*Yprev[i])
            if i == N
                r += dt*gR/V*Yenv
            end
            w.rhs[i] = r
        end
        thomas_solve!(Ynew,w.dl,w.d,w.du,w.rhs,w.cpv,w.dpv)

        # ------------------------------------------------------------------
        # 热：Cveff(Y) dT/dt|ξ = div(k grad T)
        #
        # 关键区别：时间项是
        #   V_new * Cveff(Y_new) * BDF2(T)
        # 而不是 BDF2[V*Cveff*T]。
        # 因而 R(t) 缩小不会通过 dV/dt 生成伪压缩热源。
        # ------------------------------------------------------------------
        @inbounds for i in 1:N
            w.coeff[i] = k_fun(Ynew[i])
        end
        Ys2, Ts2, _, βh = surface_state(Ynew[end],Tnew[end],Rnew,N,Yenv,Tenv)
        lastYs, lastTs = Ys2, Ts2

        @inbounds for i in 1:N
            ξL = (i-1)/N
            ξR = i/N
            V = πL*Rnew^2*(ξR^2-ξL^2)
            Cv = Cveff(Ynew[i])
            gL = 0.0
            gR = 0.0

            if i > 1
                A = 2.0*πL*Rnew*ξL
                gL = A*hmean(w.coeff[i-1],w.coeff[i])/dr
            end
            if i < N
                A = 2.0*πL*Rnew*ξR
                gR = A*hmean(w.coeff[i],w.coeff[i+1])/dr
            else
                A = 2.0*πL*Rnew
                gR = A*βh
            end

            w.dl[i] = i > 1 ? -dt*gL : 0.0
            w.du[i] = i < N ? -dt*gR : 0.0
            w.d[i] = fac*V*Cv + dt*(gL+gR)

            # 非守恒温度方程：Cv 仅作为当前时刻的热容系数。
            r = firststep ? V*Cv*Tcur[i] : V*Cv*(2.0*Tcur[i]-0.5*Tprev[i])
            if i == N
                r += dt*gR*Tenv
            end
            w.rhs[i] = r
        end
        thomas_solve!(Tnew,w.dl,w.d,w.du,w.rhs,w.cpv,w.dpv)

        err = 0.0
        @inbounds for i in 1:N
            err = max(err,abs(Ynew[i]-w.oldY[i])/(1e-8+abs(Ynew[i])))
            err = max(err,abs(Tnew[i]-w.oldT[i])/(1e-6+abs(Tnew[i])))
        end
        if err < PICARD_TOL
            return it,lastYs,lastTs
        end
    end

    @warn "Picard 未在最大迭代次数内达到容差" maxiter=PICARD_MAXITER
    return PICARD_MAXITER,lastYs,lastTs
end

# ============================== 固定绝对半径采样 ==============================
function sample_profile(profile, surfval, R, r, N)
    r > R + 1e-12 && return missing
    dr = R/N
    if r <= 0.0
        return N >= 2 ? (9.0*profile[1]-profile[2])/8 : profile[1]
    end
    r1 = 0.5*dr
    rN = R-0.5*dr
    if r < r1
        if N >= 2
            c0 = (9.0*profile[1]-profile[2])/8
            b = (profile[2]-profile[1])/((1.5*dr)^2-(0.5*dr)^2)
            return c0+b*r^2
        else
            return profile[1]
        end
    elseif r >= rN
        α = (r-rN)/(R-rN)
        return (1-α)*profile[end]+α*surfval
    else
        x = r/dr-0.5
        i = clamp(floor(Int,x)+1,1,N-1)
        rL = (i-0.5)dr
        α = (r-rL)/dr
        return (1-α)*profile[i]+α*profile[i+1]
    end
end

# ============================== 主模拟 ==============================
function simulate(N::Int,dt::Float64;save_profiles::Bool=true,save_viz::Bool=false)
    Yprev = fill(Y0,N)
    Tprev = fill(T0K,N)
    Ycur = fill(Y0,N)
    Tcur = fill(T0K,N)
    w = Work(N)

    t = 0.0
    step = 0
    prevmax = Y0
    drytime = NaN
    endY = copy(Ycur)
    endT = copy(Tcur)
    endR = radius(0.0)
    endYs = Y0
    endTs = T0K

    target_cm = collect(0.0:0.1:2.0)
    target_m = 0.01 .* target_cm

    out_t = Float64[]
    out_R = Float64[]
    out_maxY = Float64[]
    out_centerY = Float64[]
    out_surfaceY = Float64[]
    out_centerT = Float64[]
    out_surfaceT = Float64[]
    out_maxT = Float64[]
    out_iter = Int[]
    profilesY = [Vector{Union{Missing,Float64}}() for _ in target_cm]

    # 可视化使用固定“绝对半径”网格 0:R0。随着药材收缩，R(t) 之外填 NaN，
    # 因而时间-半径热力图会自然形成移动上边界；GIF 再把径向解旋转成二维圆盘。
    viz_r_cm = collect(range(0.0,100.0*R0,length=VIZ_RADIAL_POINTS))
    viz_r_m = 0.01 .* viz_r_cm
    vizY = Vector{Vector{Float32}}()
    vizT = Vector{Vector{Float32}}()

    peak_internal_TK = T0K
    peak_env_TK = env_TK(0.0)

    function save_state!(tt,RR,Ys,Ts,iters,Yv,Tv)
        push!(out_t,tt)
        push!(out_R,RR)
        push!(out_maxY,maximum(Yv))
        push!(out_centerY,Yv[1])
        push!(out_surfaceY,Ys)
        push!(out_centerT,Tv[1])
        push!(out_surfaceT,Ts)
        push!(out_maxT,maximum(Tv))
        push!(out_iter,iters)
        if save_profiles
            for j in eachindex(target_m)
                push!(profilesY[j],sample_profile(Yv,Ys,RR,target_m[j],N))
            end
        end
        if save_viz
            rowY = fill(Float32(NaN),length(viz_r_m))
            rowT = fill(Float32(NaN),length(viz_r_m))
            @inbounds for j in eachindex(viz_r_m)
                yy = sample_profile(Yv,Ys,RR,viz_r_m[j],N)
                tt2 = sample_profile(Tv,Ts,RR,viz_r_m[j],N)
                if !ismissing(yy)
                    rowY[j] = Float32(yy)
                    rowT[j] = Float32(tt2)
                end
            end
            push!(vizY,rowY)
            push!(vizT,rowT)
        end
    end

    Rcur = radius(0.0)
    save_state!(0.0,Rcur,Y0,T0K,0,Ycur,Tcur)

    save_every_steps = round(Int,SAVE_DT/dt)
    abs(save_every_steps*dt-SAVE_DT) > 1e-9 && error("SAVE_DT 必须为 dt 的整数倍")

    while t < TMAX-1e-12
        step += 1
        tnew = step*dt
        Rnew = radius(tnew)
        Te = env_TK(tnew)
        Ye = env_Y(tnew)
        firststep = step == 1

        iters,Ys,Ts = solve_step!(w,Ycur,Tcur,Yprev,Tprev,Rnew,Te,Ye,dt,N,firststep)
        Ynext,Tnext = w.Ynext,w.Tnext
        mY = maximum(Ynext)

        peak_internal_TK = max(peak_internal_TK,maximum(Tnext),Ts)
        peak_env_TK = max(peak_env_TK,Te)

        if isnan(drytime) && mY <= Y_TARGET
            frac = (prevmax-Y_TARGET)/(prevmax-mY)
            drytime = (tnew-dt)+frac*dt
            endR = radius(drytime)
            @inbounds for i in 1:N
                endY[i] = (1-frac)*Ycur[i]+frac*Ynext[i]
                endT[i] = (1-frac)*Tcur[i]+frac*Tnext[i]
            end
            endYs,endTs,_,_ = surface_state(endY[end],endT[end],endR,N,env_Y(drytime),env_TK(drytime))
        end
        prevmax = mY

        if step % save_every_steps == 0
            save_state!(tnew,Rnew,Ys,Ts,iters,Ynext,Tnext)
        end

        # 交换缓冲区
        Yprev,Ycur,w.Ynext = Ycur,w.Ynext,Yprev
        Tprev,Tcur,w.Tnext = Tcur,w.Tnext,Tprev
        Rcur = Rnew
        t = tnew

        if !isnan(drytime)
            break
        end
    end

    isnan(drytime) && error("在 TMAX=$(TMAX/3600) h 内仍未达到 max(Y)≤$Y_TARGET")

    return (;N,dt,drytime,endY,endT,endR,endYs,endTs,target_cm,target_m,
            out_t,out_R,out_maxY,out_centerY,out_surfaceY,out_centerT,out_surfaceT,out_maxT,out_iter,
            profilesY,viz_r_cm,vizY,vizT,peak_internal_TK,peak_env_TK)
end

# ============================== 输出 ==============================
function write_outputs(sol)
    # ---------- 1. result4：每60s、固定绝对半径0:0.1:2 cm ----------
    df = DataFrame()
    df[!,Symbol("时间/s")] = sol.out_t
    for (j,rcm) in enumerate(sol.target_cm)
        df[!,Symbol(@sprintf("%.1f",rcm))] = sol.profilesY[j]
    end
    df[!,Symbol("药材表面半径/cm")] = 100 .* sol.out_R
    df[!,Symbol("药材表面水分浓度")] = sol.out_surfaceY

    model_result = joinpath(ROOT,"result4_effective_heat_capacity.xlsx")
    XLSX.writetable(model_result,df;overwrite=true,sheetname="水分浓度")
    if WRITE_CANONICAL_RESULT4
        XLSX.writetable(joinpath(ROOT,"result4.xlsx"),df;overwrite=true,sheetname="水分浓度")
    end

    # ---------- 2. 诊断 ----------
    diag = DataFrame(
        Symbol("时间/s") => sol.out_t,
        Symbol("时间/h") => sol.out_t ./ 3600,
        Symbol("R/cm") => 100 .* sol.out_R,
        Symbol("dRdt/(cm/s)") => 100 .* radius_dot.(sol.out_t),
        Symbol("div_v/(1/s)") => [2.0*radius_dot(t)/radius(t) for t in sol.out_t],
        Symbol("rho_d/rho_d0") => [(R0/R)^2 for R in sol.out_R],
        Symbol("maxY") => sol.out_maxY,
        Symbol("centerY") => sol.out_centerY,
        Symbol("surfaceY") => sol.out_surfaceY,
        Symbol("centerT/°C") => sol.out_centerT .- 273.15,
        Symbol("surfaceT/°C") => sol.out_surfaceT .- 273.15,
        Symbol("maxT/°C") => sol.out_maxT .- 273.15,
        Symbol("Picard迭代") => sol.out_iter,
    )
    dinfo = dry_density_plot_info()
    if dinfo.absolute
        diag[!,Symbol("rho_d/(kg_dry/m^3)")] = [dinfo.rho0*dry_density_ratio(R) for R in sol.out_R]
    end
    CSV.write(joinpath(ROOT,"q4_effective_heat_capacity_diagnostics.csv"),diag)

    # ---------- 3. 表6摘要：6 h、12 h…… + 精确结束时刻 ----------
    summary = DataFrame(
        Symbol("时间/h") => Float64[],
        Symbol("表面半径/cm") => Float64[],
        Symbol("0.0cm") => Union{Missing,Float64}[],
        Symbol("0.5cm") => Union{Missing,Float64}[],
        Symbol("1.0cm") => Union{Missing,Float64}[],
        Symbol("1.5cm") => Union{Missing,Float64}[],
        Symbol("2.0cm") => Union{Missing,Float64}[],
        Symbol("表面水分") => Float64[],
        Symbol("中心温度/°C") => Float64[],
        Symbol("表面温度/°C") => Float64[],
        Symbol("maxY") => Float64[]
    )

    for hh in 6.0:6.0:floor(sol.drytime/21600)*6.0
        idx = argmin(abs.(sol.out_t .- 3600.0*hh))
        vals = Union{Missing,Float64}[]
        for rcm in (0.0,0.5,1.0,1.5,2.0)
            j = round(Int,rcm/0.1)+1
            push!(vals,sol.profilesY[j][idx])
        end
        push!(summary,(hh,100.0*sol.out_R[idx],vals[1],vals[2],vals[3],vals[4],vals[5],
                       sol.out_surfaceY[idx],sol.out_centerT[idx]-273.15,
                       sol.out_surfaceT[idx]-273.15,sol.out_maxY[idx]))
    end

    endvals = Union{Missing,Float64}[]
    for rcm in (0.0,0.5,1.0,1.5,2.0)
        push!(endvals,sample_profile(sol.endY,sol.endYs,sol.endR,0.01*rcm,sol.N))
    end
    push!(summary,(sol.drytime/3600,100.0*sol.endR,endvals[1],endvals[2],endvals[3],endvals[4],endvals[5],
                   sol.endYs,sol.endT[1]-273.15,sol.endTs-273.15,maximum(sol.endY)))
    CSV.write(joinpath(ROOT,"table6_effective_heat_capacity.csv"),summary)

    # ---------- 4. 精确结束剖面 ----------
    enddf = DataFrame(Symbol("r/cm")=>Float64[],Symbol("Y")=>Float64[],Symbol("T/°C")=>Float64[])
    for rcm in sol.target_cm
        r = 0.01*rcm
        r <= sol.endR+1e-12 || continue
        y = sample_profile(sol.endY,sol.endYs,sol.endR,r,sol.N)
        temp = sample_profile(sol.endT,sol.endTs,sol.endR,r,sol.N)
        push!(enddf,(rcm,Float64(y),Float64(temp)-273.15))
    end
    push!(enddf,(100.0*sol.endR,sol.endYs,sol.endTs-273.15))
    sort!(enddf,Symbol("r/cm"))
    CSV.write(joinpath(ROOT,"end_profile_effective_heat_capacity.csv"),enddf)

    # ---------- 5. 模型与结论 ----------
    open(joinpath(ROOT,"drying_time_effective_heat_capacity.txt"),"w") do io
        @printf(io,"model = Cveff(Y) * DT/Dt = div(k grad T), no compression-heating term\n")
        @printf(io,"D_formula = 4.2e-4 * exp(-0.30/Y) * exp(-3850/T)\n")
        @printf(io,"drying_time_s = %.6f\n",sol.drytime)
        @printf(io,"drying_time_h = %.9f\n",sol.drytime/3600)
        @printf(io,"radius_at_end_cm = %.9f\n",100.0*sol.endR)
        @printf(io,"center_Y_at_end = %.9f\n",sol.endY[1])
        @printf(io,"surface_Y_at_end = %.9f\n",sol.endYs)
        @printf(io,"center_T_at_end_C = %.9f\n",sol.endT[1]-273.15)
        @printf(io,"surface_T_at_end_C = %.9f\n",sol.endTs-273.15)
        @printf(io,"peak_internal_temperature_C = %.9f\n",sol.peak_internal_TK-273.15)
        @printf(io,"peak_environment_temperature_C = %.9f\n",sol.peak_env_TK-273.15)
        @printf(io,"internal_minus_environment_peak_K = %.12e\n",sol.peak_internal_TK-sol.peak_env_TK)
    end

    # 温度最大值原理检查：无内热源时不应明显超过经历过的最高环境温度。
    overshoot = sol.peak_internal_TK-sol.peak_env_TK
    if overshoot > 1e-3
        @warn "检测到内部温度超过历史最高环境温度，请检查时间步/边界条件" overshoot_K=overshoot
    else
        @printf("温度检查通过：峰值内部温度 - 峰值环境温度 = %.6e K\n",overshoot)
    end
end


# ============================== 可视化输出 ==============================
function profiles_to_matrix(vv::Vector{Vector{Float32}})
    isempty(vv) && error("没有保存可视化剖面；请用 save_viz=true 运行主计算")
    nr = length(vv[1])
    nt = length(vv)
    M = Matrix{Float64}(undef,nr,nt)
    @inbounds for j in 1:nt
        M[:,j] .= Float64.(vv[j])
    end
    return M
end

function finite_extrema(A)
    lo = Inf
    hi = -Inf
    for x in A
        if isfinite(x)
            lo = min(lo,x)
            hi = max(hi,x)
        end
    end
    isfinite(lo) || error("可视化矩阵没有有限值")
    if hi <= lo
        hi = lo + max(abs(lo),1.0)*1e-12
    end
    return lo,hi
end

# 把固定绝对半径上的一维轴对称剖面旋转为二维圆盘。
# R(t) 外全部设为 NaN；坐标轴范围固定为初始半径，因此能直接看见圆盘收缩。
function radial_profile_to_disk(profile::AbstractVector,
                                radial_cm::AbstractVector,
                                Rcm::Float64,
                                xy_cm::AbstractVector)
    n = length(xy_cm)
    Z = fill(NaN,n,n)
    lastfinite = findlast(isfinite,profile)
    lastfinite === nothing && return Z
    rlast = radial_cm[lastfinite]

    @inbounds for iy in 1:n
        y = xy_cm[iy]
        for ix in 1:n
            x = xy_cm[ix]
            rr = hypot(x,y)
            rr <= Rcm || continue

            if lastfinite == 1 || rr >= rlast
                Z[iy,ix] = Float64(profile[lastfinite])
                continue
            end

            j = searchsortedlast(radial_cm,rr)
            j = clamp(j,1,lastfinite-1)
            r1 = radial_cm[j]
            r2 = radial_cm[j+1]
            z1 = Float64(profile[j])
            z2 = Float64(profile[j+1])
            if isfinite(z1) && isfinite(z2) && r2 > r1
                a = (rr-r1)/(r2-r1)
                Z[iy,ix] = (1-a)*z1 + a*z2
            elseif isfinite(z1)
                Z[iy,ix] = z1
            else
                Z[iy,ix] = Float64(profile[lastfinite])
            end
        end
    end
    return Z
end

function write_time_radius_heatmaps(sol)
    heatdir = joinpath(ROOT,"heatmaps")
    mkpath(heatdir)

    t_h = sol.out_t ./ 3600.0
    r_cm = sol.viz_r_cm
    Ymat = profiles_to_matrix(sol.vizY)
    Tmat = profiles_to_matrix(sol.vizT) .- 273.15
    ymin,ymax = finite_extrema(Ymat)
    tmin,tmax = finite_extrema(Tmat)

    pY = heatmap(t_h,r_cm,Ymat;
        xlabel="Time (h)",ylabel="Distance from center (cm)",
        title="Moisture evolution with moving boundary",
        colorbar_title="Y (kg/kg)",c=:viridis,clims=(ymin,ymax),
        size=(1100,720),dpi=300,framestyle=:box)
    plot!(pY,t_h,100.0 .* sol.out_R;color=:black,lw=2.2,label="Surface R(t)")
    savefig(pY,joinpath(heatdir,"moisture_time_radius_heatmap.png"))

    pT = heatmap(t_h,r_cm,Tmat;
        xlabel="Time (h)",ylabel="Distance from center (cm)",
        title="Temperature evolution with moving boundary",
        colorbar_title="Temperature (degC)",c=:plasma,clims=(tmin,tmax),
        size=(1100,720),dpi=300,framestyle=:box)
    plot!(pT,t_h,100.0 .* sol.out_R;color=:black,lw=2.2,label="Surface R(t)")
    savefig(pT,joinpath(heatdir,"temperature_time_radius_heatmap.png"))

    println("二维热力图已写入：",heatdir)
end

function write_shrinking_disk_gif(sol)
    animdir = joinpath(ROOT,"animations")
    mkpath(animdir)

    nt = length(sol.out_t)
    stride = max(1,ceil(Int,nt/GIF_MAX_FRAMES))
    frame_idx = collect(1:stride:nt)
    if frame_idx[end] != nt
        push!(frame_idx,nt)
    end

    Ymat = profiles_to_matrix(sol.vizY)
    TmatC = profiles_to_matrix(sol.vizT) .- 273.15
    ymin,ymax = finite_extrema(Ymat)
    tmin,tmax = finite_extrema(TmatC)

    dinfo = dry_density_plot_info()
    rho_series = if dinfo.absolute
        [dinfo.rho0*dry_density_ratio(R) for R in sol.out_R]
    else
        [dry_density_ratio(R) for R in sol.out_R]
    end
    rhomin,rhomax = extrema(rho_series)
    if rhomax <= rhomin
        rhomax = rhomin + 1e-12
    end

    R0cm = 100.0*R0
    xy = collect(range(-R0cm,R0cm,length=GIF_GRID_N))
    theta = range(0.0,2pi,length=361)

    anim = @animate for idx in frame_idx
        Rcm = 100.0*sol.out_R[idx]
        Ydisk = radial_profile_to_disk(@view(Ymat[:,idx]),sol.viz_r_cm,Rcm,xy)
        Tdisk = radial_profile_to_disk(@view(TmatC[:,idx]),sol.viz_r_cm,Rcm,xy)
        rhoval = rho_series[idx]
        Rdisk = fill(NaN,GIF_GRID_N,GIF_GRID_N)
        @inbounds for iy in 1:GIF_GRID_N
            for ix in 1:GIF_GRID_N
                if hypot(xy[ix],xy[iy]) <= Rcm
                    Rdisk[iy,ix] = rhoval
                end
            end
        end

        cx = Rcm .* cos.(theta)
        cy = Rcm .* sin.(theta)
        th = sol.out_t[idx]/3600.0

        p1 = heatmap(xy,xy,Ydisk;
            aspect_ratio=:equal,xlims=(-R0cm,R0cm),ylims=(-R0cm,R0cm),
            xlabel="x (cm)",ylabel="y (cm)",
            title=@sprintf("Moisture, t=%.2f h",th),
            colorbar_title="Y (kg/kg)",c=:viridis,clims=(ymin,ymax),
            legend=false,framestyle=:box)
        plot!(p1,cx,cy;color=:black,lw=1.5,label=false)

        p2 = heatmap(xy,xy,Tdisk;
            aspect_ratio=:equal,xlims=(-R0cm,R0cm),ylims=(-R0cm,R0cm),
            xlabel="x (cm)",ylabel="y (cm)",
            title=@sprintf("Temperature, R=%.3f cm",Rcm),
            colorbar_title="degC",c=:plasma,clims=(tmin,tmax),
            legend=false,framestyle=:box)
        plot!(p2,cx,cy;color=:black,lw=1.5,label=false)

        p3 = heatmap(xy,xy,Rdisk;
            aspect_ratio=:equal,xlims=(-R0cm,R0cm),ylims=(-R0cm,R0cm),
            xlabel="x (cm)",ylabel="y (cm)",
            title="Dry-solid density",
            colorbar_title=dinfo.label,c=:magma,clims=(rhomin,rhomax),
            legend=false,framestyle=:box)
        plot!(p3,cx,cy;color=:black,lw=1.5,label=false)

        plot(p1,p2,p3;layout=(1,3),size=(1800,590))
    end

    outfile = joinpath(animdir,"coupled_shrinking_disk.gif")
    gif(anim,outfile;fps=GIF_FPS)
    println("二维圆盘动力学 GIF 已写入：",outfile)
end

function write_visualizations(sol)
    MAKE_VISUALIZATIONS || return
    isempty(sol.vizY) && error("MAKE_VISUALIZATIONS=true，但主计算没有保存可视化剖面")
    write_time_radius_heatmaps(sol)
    write_shrinking_disk_gif(sol)

    dinfo = dry_density_plot_info()
    if !dinfo.absolute
        println("注意：没有给定真实 rho_d0，因此 GIF 第三幅显示 rho_d/rho_d0，而不是 kg/m^3。")
        println("若要绝对干密度，把 DRY_DENSITY_MODE 改成 :user，并设置 RHO_D0_USER。")
    end
end

# ============================== 运行 ==============================
println("ROOT = ",ROOT)
println("附件1 = ",ENV_FILE)
println("附件2 = ",RAD_FILE)
println("模型：有效体积热容 Cveff*dT/dt；不再对 V*Cveff*T 作守恒时间微分。")
println("扩散系数：D = 4.2e-4 exp(-0.30/Y) exp(-3850/T).")
println("开始主计算：N=$N_MAIN, dt=$DT_MAIN s ...")

@time main_sol = simulate(N_MAIN,DT_MAIN;save_profiles=true,save_viz=MAKE_VISUALIZATIONS)
write_outputs(main_sol)
if MAKE_VISUALIZATIONS
    println("开始生成二维热力图和收缩圆盘 GIF ...")
    write_visualizations(main_sol)
end

@printf("主计算烘干时长 = %.9f h (%.3f s)\n",main_sol.drytime/3600,main_sol.drytime)
@printf("烘干结束半径 = %.6f cm\n",100main_sol.endR)
@printf("历史最高内部温度 = %.6f °C\n",main_sol.peak_internal_TK-273.15)
@printf("历史最高环境温度 = %.6f °C\n",main_sol.peak_env_TK-273.15)

if RUN_CONVERGENCE_CHECK
    println("开始网格/时间步收敛检查 ...")
    cases = [(400,10.0),(800,5.0),(1600,2.0),(1600,1.0)]
    cdf = DataFrame(N=Int[],dt_s=Float64[],drying_h=Float64[],delta_to_main_s=Float64[])
    for (N,dt) in cases
        if N == N_MAIN && dt == DT_MAIN
            h = main_sol.drytime/3600
        else
            @printf("  N=%d, dt=%.1f s ...\n",N,dt)
            s = simulate(N,dt;save_profiles=false,save_viz=false)
            h = s.drytime/3600
        end
        push!(cdf,(N,dt,h,(h-main_sol.drytime/3600)*3600))
    end
    CSV.write(joinpath(ROOT,"convergence_effective_heat_capacity.csv"),cdf)
    println(cdf)
end

println("完成。所有输出均写入：",ROOT)
println("主要文件：")
println("  result4_effective_heat_capacity.xlsx")
println("  result4.xlsx（若 WRITE_CANONICAL_RESULT4=true）")
println("  table6_effective_heat_capacity.csv")
println("  q4_effective_heat_capacity_diagnostics.csv")
println("  end_profile_effective_heat_capacity.csv")
println("  drying_time_effective_heat_capacity.txt")
println("  convergence_effective_heat_capacity.csv")
if MAKE_VISUALIZATIONS
    println("  heatmaps/moisture_time_radius_heatmap.png")
    println("  heatmaps/temperature_time_radius_heatmap.png")
    println("  animations/coupled_shrinking_disk.gif")
end
