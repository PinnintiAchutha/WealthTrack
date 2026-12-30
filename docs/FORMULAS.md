# Financial Formulas & Quantitative Reference — WealthTrack

All calculations in WealthTrack are executed locally using `Decimal`, `NumPy`, `Pandas`, and `Scikit-learn`.

---

## 1. Debt & Loan Mathematics (`loans/`)

### Equated Monthly Installment (EMI)
For principal $P$, monthly interest rate $r = \frac{\text{APR}}{12 \times 100}$, and tenure $n$ months:
$$\text{EMI} = \frac{P \cdot r \cdot (1 + r)^n}{(1 + r)^n - 1}$$
When $r = 0$, $\text{EMI} = \frac{P}{n}$.

### Refinance Break-Even (`loans/refinance.py`)
Given monthly payment savings $\Delta \text{EMI} = \text{EMI}_{\text{old}} - \text{EMI}_{\text{new}}$ and closing costs $C$:
$$\text{Break-Even Months} = \left\lceil \frac{C}{\Delta \text{EMI}} \right\rceil$$

### Credit Card Payoff Trap (`loans/credit_card_simulator.py`)
Compares minimum-payment amortization ($\max(\text{balance} \times \text{min\_pct}, \text{floor})$) against a fixed monthly payment schedule, reporting exact months to payoff and total interest paid.

---

## 2. Investment Portfolio Analytics (`investments/`)

### Compound Annual Growth Rate (CAGR)
For beginning value $V_0$, ending value $V_t$, and holding period $t$ years:
$$\text{CAGR} = \left(\frac{V_t}{V_0}\right)^{1/t} - 1$$

### Extended Internal Rate of Return (XIRR) (`investments/analytics.py`)
Solved locally via Newton-Raphson root finding on dated cashflows $(CF_i, d_i)$:
$$f(r) = \sum_{i} \frac{CF_i}{(1 + r)^{(d_i - d_0)/365}} = 0$$

### FIFO Tax Lot Accounting (`investments/tax_lots.py`)
Sell orders consume the oldest open buy lots first (First-In, First-Out), computing exact cost basis, realized capital gain/loss, and short-term vs. long-term classification based on holding duration ($\ge 365$ days).

---

## 3. Budgeting & Savings (`budgets/`, `savings/`)

### 50/30/20 Rule Analyzer (`budgets/rule_50_30_20.py`)
Categorizes monthly outflows into **Needs** (target 50%), **Wants** (target 30%), and **Savings** (target 20%) relative to total monthly income.

### Zero-Based Budgeting (`budgets/zero_based.py`)
$$\text{Unallocated} = \text{Monthly Income} - \sum_{c} \text{Allocation}_c$$
A budget is balanced when $\text{Unallocated} = 0$.

---

## 4. Analytics & Offline Forecasting (`analytics/`, `forecasting/`)

### Spending Anomaly Detection (`analytics/anomalies.py`)
- **Z-Score**: $z = \frac{x - \mu}{\sigma}$, flagging transactions with $|z| \ge \text{threshold}$ (default $2.0$).
- **IQR Fence**: Flags values outside $[Q_1 - 1.5 \cdot \text{IQR}, Q_3 + 1.5 \cdot \text{IQR}]$.

### Monte Carlo Wealth Simulation (`forecasting/monte_carlo.py`)
Simulates $N$ stochastic monthly paths using log-normal return shocks:
$$S_{t+1} = (S_t + C_{\text{monthly}}) \cdot \exp\left(\left(\mu_m - \frac{\sigma_m^2}{2}\right) + \sigma_m Z_t\right), \quad Z_t \sim \mathcal{N}(0, 1)$$
Reports P10 (conservative), P50 (median), and P90 (optimistic) terminal wealth percentiles. *All outputs are explicitly labeled as estimates.*
