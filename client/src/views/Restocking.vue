<template>
  <div class="restocking">
    <div class="page-header">
      <h2>{{ t('restocking.title') }}</h2>
      <p>{{ t('restocking.description') }}</p>
    </div>

    <div v-if="loading" class="loading">{{ t('common.loading') }}</div>
    <div v-else-if="error" class="error">{{ error }}</div>
    <div v-else>
      <div v-if="successMessage" class="banner success-banner" role="status">{{ successMessage }}</div>
      <div v-if="submitError" class="error" role="alert">{{ submitError }}</div>

      <div class="card budget-card">
        <div class="budget-header">
          <label for="budget-slider" class="budget-label">{{ t('restocking.budget') }}</label>
          <div class="budget-value">{{ formatCurrency(budget, currentCurrency) }}</div>
        </div>
        <input
          id="budget-slider"
          v-model.number="budget"
          class="budget-slider"
          type="range"
          min="0"
          max="250000"
          step="1000"
          :aria-label="t('restocking.budgetSlider')"
          :style="{ '--fill': budgetPercent + '%' }"
        />
        <div class="slider-scale">
          <span>{{ formatCurrency(0, currentCurrency) }}</span>
          <span>{{ formatCurrency(MAX_BUDGET, currentCurrency) }}</span>
        </div>
      </div>

      <div class="stats-grid">
        <div class="stat-card info">
          <div class="stat-label">{{ t('restocking.budget') }}</div>
          <div class="stat-value">{{ formatCurrency(budget, currentCurrency) }}</div>
        </div>
        <div class="stat-card success">
          <div class="stat-label">{{ t('restocking.allocated') }}</div>
          <div class="stat-value">{{ formatCurrency(allocated, currentCurrency) }}</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">{{ t('restocking.remaining') }}</div>
          <div class="stat-value">{{ formatCurrency(remaining, currentCurrency) }}</div>
        </div>
        <div class="stat-card warning">
          <div class="stat-label">{{ t('restocking.leadTime') }}</div>
          <div class="stat-value">{{ t('restocking.days', { count: orderLeadTime }) }}</div>
        </div>
      </div>

      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t('restocking.recommendations') }} ({{ recommendations.length }})</h3>
          <button
            type="button"
            class="place-order-btn"
            :disabled="recommendations.length === 0 || submitting"
            @click="placeOrder"
          >
            {{ submitting ? t('restocking.submitting') : t('restocking.placeOrder') }}
          </button>
        </div>

        <div v-if="recommendations.length === 0" class="empty-state">
          {{ candidates.length === 0 ? t('restocking.noCandidates') : t('restocking.empty') }}
        </div>
        <div v-else class="table-container">
          <table>
            <thead>
              <tr>
                <th>{{ t('restocking.table.sku') }}</th>
                <th>{{ t('restocking.table.item') }}</th>
                <th>{{ t('restocking.table.trend') }}</th>
                <th class="num">{{ t('restocking.table.demand') }}</th>
                <th class="num">{{ t('restocking.table.quantity') }}</th>
                <th class="num">{{ t('restocking.table.unitCost') }}</th>
                <th class="num">{{ t('restocking.table.lineTotal') }}</th>
                <th>{{ t('restocking.table.supplier') }}</th>
                <th class="num">{{ t('restocking.table.leadTime') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="rec in recommendations" :key="rec.sku">
                <td><strong>{{ rec.sku }}</strong></td>
                <td>{{ translateProductName(rec.name) }}</td>
                <td>
                  <span :class="['badge', rec.trend]">{{ t(`trends.${rec.trend}`) }}</span>
                </td>
                <td class="num">{{ rec.current_demand }} &rarr; {{ rec.forecasted_demand }}</td>
                <td class="num">
                  <strong>{{ rec.quantity }}</strong>
                  <span v-if="rec.partial" class="partial-label">{{ t('restocking.partial') }}</span>
                </td>
                <td class="num">{{ formatCurrencyWithDecimals(rec.unit_cost, currentCurrency, 2) }}</td>
                <td class="num">{{ formatCurrencyWithDecimals(rec.line_total, currentCurrency, 2) }}</td>
                <td>{{ rec.supplier }}</td>
                <td class="num">{{ rec.lead_time_days }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { api } from '../api'
import { useI18n } from '../composables/useI18n'
import { formatCurrency, formatCurrencyWithDecimals } from '../utils/currency'

const { t, currentCurrency, translateProductName } = useI18n()

const MAX_BUDGET = 250000

const loading = ref(true)
const error = ref(null)
const forecasts = ref([])
const budget = ref(100000)
const submitting = ref(false)
const submitError = ref(null)
const successMessage = ref(null)

const budgetPercent = computed(() => (budget.value / MAX_BUDGET) * 100)

// Non-decreasing items with valid data, ranked by growth then forecasted demand
const candidates = computed(() => {
  return forecasts.value
    .filter(f => f.trend !== 'decreasing' && f.unit_cost > 0 && f.forecasted_demand > 0)
    .map(f => ({
      ...f,
      growth: f.current_demand > 0
        ? (f.forecasted_demand - f.current_demand) / f.current_demand
        : (f.forecasted_demand > 0 ? Infinity : 0)
    }))
    .sort((a, b) => (b.growth - a.growth) || (b.forecasted_demand - a.forecasted_demand))
})

// Priority fill: whole items while they fit; otherwise the largest affordable quantity, then continue
const recommendations = computed(() => {
  let left = budget.value
  const result = []
  for (const item of candidates.value) {
    const fullCost = item.forecasted_demand * item.unit_cost
    let quantity = 0
    if (fullCost <= left) {
      quantity = item.forecasted_demand
    } else {
      quantity = Math.floor(left / item.unit_cost)
    }
    if (quantity < 1) continue
    const lineTotal = Math.round(quantity * item.unit_cost * 100) / 100
    left = Math.round((left - lineTotal) * 100) / 100
    result.push({
      sku: item.item_sku,
      name: item.item_name,
      trend: item.trend,
      current_demand: item.current_demand,
      forecasted_demand: item.forecasted_demand,
      quantity,
      partial: quantity < item.forecasted_demand,
      unit_cost: item.unit_cost,
      line_total: lineTotal,
      supplier: item.supplier,
      lead_time_days: item.lead_time_days
    })
  }
  return result
})

const allocated = computed(() =>
  Math.round(recommendations.value.reduce((sum, r) => sum + r.line_total, 0) * 100) / 100
)
const remaining = computed(() => Math.max(0, Math.round((budget.value - allocated.value) * 100) / 100))
const orderLeadTime = computed(() =>
  recommendations.value.reduce((max, r) => Math.max(max, r.lead_time_days), 0)
)

const loadData = async () => {
  try {
    loading.value = true
    error.value = null
    forecasts.value = await api.getDemandForecasts()
  } catch (err) {
    error.value = t('restocking.loadFailed') + ': ' + err.message
    console.error('Load error:', err)
  } finally {
    loading.value = false
  }
}

const placeOrder = async () => {
  if (recommendations.value.length === 0 || submitting.value) return
  submitting.value = true
  submitError.value = null
  successMessage.value = null
  try {
    const order = await api.createRestockOrder({
      budget: budget.value,
      items: recommendations.value.map(r => ({ sku: r.sku, quantity: r.quantity }))
    })
    successMessage.value = t('restocking.orderSuccess', {
      orderNumber: order.order_number,
      days: order.lead_time_days
    })
    // Refresh data after a successful order
    try {
      forecasts.value = await api.getDemandForecasts()
    } catch (refreshErr) {
      console.error('Refresh error:', refreshErr)
    }
  } catch (err) {
    const detail = err.response?.data?.detail
    submitError.value = typeof detail === 'string'
      ? detail
      : t('restocking.orderFailed') + (err.message ? ': ' + err.message : '')
  } finally {
    submitting.value = false
  }
}

onMounted(loadData)
</script>

<style scoped>
.budget-card {
  margin-bottom: 1.25rem;
}

.budget-header {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  margin-bottom: 1rem;
}

.budget-label {
  color: #64748b;
  font-size: 0.875rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

.budget-value {
  font-size: 2.25rem;
  font-weight: 700;
  color: #0f172a;
  letter-spacing: -0.025em;
}

.budget-slider {
  -webkit-appearance: none;
  appearance: none;
  width: 100%;
  height: 8px;
  border-radius: 4px;
  outline: none;
  cursor: pointer;
  background: linear-gradient(to right, #2563eb 0%, #2563eb var(--fill), #e2e8f0 var(--fill), #e2e8f0 100%);
}

.budget-slider::-webkit-slider-thumb {
  -webkit-appearance: none;
  appearance: none;
  width: 22px;
  height: 22px;
  border-radius: 50%;
  background: #ffffff;
  border: 2px solid #2563eb;
  box-shadow: 0 1px 3px rgba(15, 23, 42, 0.2);
}

.budget-slider::-moz-range-thumb {
  width: 18px;
  height: 18px;
  border-radius: 50%;
  background: #ffffff;
  border: 2px solid #2563eb;
  box-shadow: 0 1px 3px rgba(15, 23, 42, 0.2);
}

.budget-slider:focus-visible {
  box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.25);
}

.slider-scale {
  display: flex;
  justify-content: space-between;
  margin-top: 0.5rem;
  font-size: 0.813rem;
  color: #64748b;
}

.banner {
  padding: 1rem;
  border-radius: 8px;
  margin: 0 0 1rem;
  font-size: 0.938rem;
  font-weight: 500;
}

.success-banner {
  background: #ecfdf5;
  border: 1px solid #a7f3d0;
  color: #065f46;
}

.place-order-btn {
  background: #0f172a;
  color: #ffffff;
  border: none;
  border-radius: 6px;
  padding: 0.625rem 1.25rem;
  font-size: 0.875rem;
  font-weight: 600;
  cursor: pointer;
  transition: background 0.2s ease;
}

.place-order-btn:hover:not(:disabled) {
  background: #1e293b;
}

.place-order-btn:disabled {
  background: #cbd5e1;
  cursor: not-allowed;
}

.empty-state {
  text-align: center;
  padding: 2.5rem 1rem;
  color: #64748b;
  font-size: 0.938rem;
}

th.num,
td.num {
  text-align: right;
  white-space: nowrap;
}

.partial-label {
  display: inline-block;
  margin-left: 0.5rem;
  padding: 0.125rem 0.5rem;
  border-radius: 4px;
  background: #fef9c3;
  color: #854d0e;
  font-size: 0.688rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.025em;
}
</style>
