<template>
  <div class="orders">
    <div class="page-header">
      <h2>{{ t('orders.title') }}</h2>
      <p>{{ t('orders.description') }}</p>
    </div>

    <div v-if="loading" class="loading">{{ t('common.loading') }}</div>
    <div v-else-if="error" class="error">{{ error }}</div>
    <div v-else>
      <div class="stats-grid">
        <div class="stat-card success">
          <div class="stat-label">{{ t('status.delivered') }}</div>
          <div class="stat-value">{{ getOrdersByStatus('Delivered').length }}</div>
        </div>
        <div class="stat-card info">
          <div class="stat-label">{{ t('status.shipped') }}</div>
          <div class="stat-value">{{ getOrdersByStatus('Shipped').length }}</div>
        </div>
        <div class="stat-card warning">
          <div class="stat-label">{{ t('status.processing') }}</div>
          <div class="stat-value">{{ getOrdersByStatus('Processing').length }}</div>
        </div>
        <div class="stat-card danger">
          <div class="stat-label">{{ t('status.backordered') }}</div>
          <div class="stat-value">{{ getOrdersByStatus('Backordered').length }}</div>
        </div>
      </div>

      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t('orders.allOrders') }} ({{ orders.length }})</h3>
        </div>
        <div class="table-container">
          <table class="orders-table">
            <thead>
              <tr>
                <th class="col-order-number">{{ t('orders.table.orderNumber') }}</th>
                <th class="col-customer">{{ t('orders.table.customer') }}</th>
                <th class="col-items">{{ t('orders.table.items') }}</th>
                <th class="col-status">{{ t('orders.table.status') }}</th>
                <th class="col-date">{{ t('orders.table.orderDate') }}</th>
                <th class="col-date">{{ t('orders.table.expectedDelivery') }}</th>
                <th class="col-value">{{ t('orders.table.totalValue') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="order in orders" :key="order.id">
                <td class="col-order-number"><strong>{{ order.order_number }}</strong></td>
                <td class="col-customer">{{ translateCustomerName(order.customer) }}</td>
                <td class="col-items">
                  <details class="items-details">
                    <summary class="items-summary">
                      {{ t('orders.itemsCount', { count: order.items.length }) }}
                    </summary>
                    <div class="items-dropdown">
                      <div v-for="(item, idx) in order.items" :key="idx" class="item-entry">
                        <span class="item-name">{{ translateProductName(item.name) }}</span>
                        <span class="item-meta">{{ t('orders.quantity') }}: {{ item.quantity }} @ {{ currencySymbol }}{{ item.unit_price }}</span>
                      </div>
                    </div>
                  </details>
                </td>
                <td class="col-status">
                  <span :class="['badge', getOrderStatusClass(order.status)]">
                    {{ t(`status.${order.status.toLowerCase()}`) }}
                  </span>
                </td>
                <td class="col-date">{{ formatDate(order.order_date) }}</td>
                <td class="col-date">{{ formatDate(order.expected_delivery) }}</td>
                <td class="col-value"><strong>{{ currencySymbol }}{{ order.total_value.toLocaleString() }}</strong></td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>

    <div class="card submitted-orders">
      <div class="card-header">
        <div>
          <h3 class="card-title">{{ t('orders.submittedOrders') }} ({{ restockOrders.length }})</h3>
          <p class="section-description">{{ t('orders.submittedOrdersDescription') }}</p>
        </div>
      </div>
      <div v-if="restockLoading" class="loading">{{ t('common.loading') }}</div>
      <div v-else-if="restockError" class="error">{{ restockError }}</div>
      <div v-else-if="restockOrders.length === 0" class="empty-state">{{ t('orders.submittedOrdersEmpty') }}</div>
      <div v-else class="restock-list">
        <details v-for="order in restockOrders" :key="order.id" class="restock-order">
          <summary class="restock-summary">
            <div class="restock-main">
              <strong class="restock-number">{{ order.order_number }}</strong>
              <span class="restock-meta">{{ t('orders.submittedOrdersSubmitted') }} {{ formatDate(order.submitted_at) }}</span>
            </div>
            <span class="badge info">{{ t('orders.submittedOrdersStatusSubmitted') }}</span>
            <div class="restock-stat">
              <span class="restock-stat-label">{{ t('orders.table.items') }}</span>
              <span>{{ t('orders.itemsCount', { count: order.items.length }) }}</span>
            </div>
            <div class="restock-stat">
              <span class="restock-stat-label">{{ t('orders.submittedOrdersTotal') }}</span>
              <strong>{{ formatCurrencyWithDecimals(order.total_cost, currentCurrency, 2) }}</strong>
            </div>
            <div class="restock-lead">
              <span class="restock-stat-label">{{ t('orders.submittedOrdersLeadTime') }}</span>
              <span class="restock-lead-value">{{ t('orders.submittedOrdersDays', { count: order.lead_time_days }) }}</span>
              <span class="restock-meta">{{ t('orders.submittedOrdersExpected', { date: formatDate(order.expected_delivery) }) }}</span>
            </div>
          </summary>
          <div class="table-container restock-items">
            <table>
              <thead>
                <tr>
                  <th>{{ t('orders.submittedOrdersSku') }}</th>
                  <th>{{ t('orders.submittedOrdersItem') }}</th>
                  <th class="num">{{ t('orders.quantity') }}</th>
                  <th class="num">{{ t('orders.submittedOrdersUnitCost') }}</th>
                  <th class="num">{{ t('orders.submittedOrdersLineTotal') }}</th>
                  <th>{{ t('orders.submittedOrdersSupplier') }}</th>
                  <th class="num">{{ t('orders.submittedOrdersItemLeadTime') }}</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="item in order.items" :key="order.id + '-' + item.sku">
                  <td><strong>{{ item.sku }}</strong></td>
                  <td>{{ translateProductName(item.name) }}</td>
                  <td class="num">{{ item.quantity }}</td>
                  <td class="num">{{ formatCurrencyWithDecimals(item.unit_cost, currentCurrency, 2) }}</td>
                  <td class="num">{{ formatCurrencyWithDecimals(item.line_total, currentCurrency, 2) }}</td>
                  <td>{{ item.supplier }}</td>
                  <td class="num">{{ t('orders.submittedOrdersDays', { count: item.lead_time_days }) }}</td>
                </tr>
              </tbody>
            </table>
          </div>
        </details>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, onMounted, onActivated, watch, computed } from 'vue'
import { api } from '../api'
import { useFilters } from '../composables/useFilters'
import { useI18n } from '../composables/useI18n'
import { formatCurrencyWithDecimals } from '../utils/currency'

export default {
  name: 'Orders',
  setup() {
    const { t, currentCurrency, translateProductName, translateCustomerName } = useI18n()

    const currencySymbol = computed(() => {
      return currentCurrency.value === 'JPY' ? '¥' : '$'
    })
    const loading = ref(true)
    const error = ref(null)
    const orders = ref([])
    const restockOrders = ref([])
    const restockLoading = ref(true)
    const restockError = ref(null)

    // Use shared filters
    const {
      selectedPeriod,
      selectedLocation,
      selectedCategory,
      selectedStatus,
      getCurrentFilters
    } = useFilters()

    const loadOrders = async () => {
      try {
        loading.value = true
        const filters = getCurrentFilters()
        const fetchedOrders = await api.getOrders(filters)

        // Sort orders by order_date (earliest first)
        orders.value = fetchedOrders.sort((a, b) => {
          const dateA = new Date(a.order_date)
          const dateB = new Date(b.order_date)
          return dateA - dateB
        })
      } catch (err) {
        error.value = 'Failed to load orders: ' + err.message
      } finally {
        loading.value = false
      }
    }

    // Watch for filter changes and reload data
    watch([selectedPeriod, selectedLocation, selectedCategory, selectedStatus], () => {
      loadOrders()
    })

    const getOrdersByStatus = (status) => {
      return orders.value.filter(order => order.status === status)
    }

    const getOrderStatusClass = (status) => {
      const statusMap = {
        'Delivered': 'success',
        'Shipped': 'info',
        'Processing': 'warning',
        'Backordered': 'danger'
      }
      return statusMap[status] || 'info'
    }

    const formatDate = (dateString) => {
      const { currentLocale } = useI18n()
      const locale = currentLocale.value === 'ja' ? 'ja-JP' : 'en-US'
      const date = new Date(dateString)
      if (isNaN(date.getTime())) return '-'
      return date.toLocaleDateString(locale, {
        year: 'numeric',
        month: 'short',
        day: 'numeric'
      })
    }

    const loadRestockOrders = async () => {
      try {
        restockLoading.value = true
        restockError.value = null
        restockOrders.value = await api.getRestockOrders()
      } catch (err) {
        restockError.value = t('orders.submittedOrdersError') + ': ' + err.message
        console.error('Restock orders load error:', err)
      } finally {
        restockLoading.value = false
      }
    }

    onMounted(() => {
      loadOrders()
      loadRestockOrders()
    })
    // Reload when the view is re-activated (e.g. kept-alive or returning to the tab)
    onActivated(() => {
      if (!restockLoading.value) loadRestockOrders()
    })

    return {
      t,
      loading,
      error,
      orders,
      getOrdersByStatus,
      getOrderStatusClass,
      formatDate,
      currencySymbol,
      currentCurrency,
      restockOrders,
      restockLoading,
      restockError,
      formatCurrencyWithDecimals,
      translateProductName,
      translateCustomerName
    }
  }
}
</script>

<style scoped>
/* Fixed table layout to prevent column shifting */
.orders-table {
  table-layout: fixed;
  width: 100%;
}

/* Column widths */
.col-order-number {
  width: 130px;
}

.col-customer {
  width: 180px;
}

.col-items {
  width: 200px;
}

.col-status {
  width: 130px;
}

.col-date {
  width: 140px;
}

.col-value {
  width: 120px;
}

/* Items details styling */
.items-details {
  position: relative;
}

.items-summary {
  cursor: pointer;
  color: #3b82f6;
  font-weight: 500;
  list-style: none;
  user-select: none;
  display: inline-block;
}

.items-summary::-webkit-details-marker {
  display: none;
}

.items-summary::before {
  content: '▶';
  display: inline-block;
  margin-right: 0.375rem;
  font-size: 0.75rem;
  transition: transform 0.2s;
}

.items-details[open] .items-summary::before {
  transform: rotate(90deg);
}

.items-summary:hover {
  color: #2563eb;
  text-decoration: underline;
}

/* Dropdown container */
.items-dropdown {
  position: absolute;
  top: 100%;
  left: 0;
  margin-top: 0.5rem;
  background: white;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06);
  padding: 0.75rem;
  z-index: 10;
  min-width: 300px;
  max-width: 400px;
}

.item-entry {
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
  padding: 0.5rem;
  border-bottom: 1px solid #f1f5f9;
}

.item-entry:last-child {
  border-bottom: none;
}

.item-name {
  font-size: 0.875rem;
  font-weight: 500;
  color: #0f172a;
}

.item-meta {
  font-size: 0.813rem;
  color: #64748b;
}

/* Submitted restock orders */
.submitted-orders {
  margin-top: 1.5rem;
}

.section-description {
  color: #64748b;
  font-size: 0.875rem;
  margin-top: 0.25rem;
}

.empty-state {
  text-align: center;
  padding: 2rem 1rem;
  color: #64748b;
  font-size: 0.938rem;
}

.restock-list {
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
}

.restock-order {
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  background: #ffffff;
}

.restock-summary {
  display: grid;
  grid-template-columns: minmax(180px, 1.2fr) auto minmax(80px, 0.6fr) minmax(110px, 0.8fr) minmax(200px, 1.3fr);
  gap: 1rem;
  align-items: center;
  padding: 0.875rem 1rem;
  cursor: pointer;
  list-style: none;
}

.restock-summary::-webkit-details-marker {
  display: none;
}

.restock-summary:hover {
  background: #f8fafc;
}

.restock-main,
.restock-stat,
.restock-lead {
  display: flex;
  flex-direction: column;
  gap: 0.125rem;
}

.restock-number {
  color: #0f172a;
  font-size: 0.938rem;
}

.restock-meta {
  color: #64748b;
  font-size: 0.813rem;
}

.restock-stat-label {
  color: #64748b;
  font-size: 0.688rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.05em;
}

.restock-lead-value {
  color: #0f172a;
  font-size: 1.25rem;
  font-weight: 700;
  letter-spacing: -0.025em;
}

.restock-items {
  border-top: 1px solid #e2e8f0;
  padding: 0.5rem 1rem 1rem;
}

.restock-items th.num,
.restock-items td.num {
  text-align: right;
  white-space: nowrap;
}
</style>
