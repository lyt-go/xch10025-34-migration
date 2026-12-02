<template>
  <section class="page">
    <header class="page-head">
      <div>
        <h2>合作项目结题交付</h2>
        <p class="page-desc">
          把按作者/登记人推断归属的旧结题记录迁移为可核实项目成果引用；同一负责人参与的北区与湿地项目共用一篇成果，唯一纸质交付件只能签收一次。
        </p>
      </div>
    </header>

    <p v-if="loading" role="status">正在读取结题交付台账…</p>
    <p v-else-if="errorMessage" role="alert" class="error-text">{{ errorMessage }}</p>
    <p v-if="flash" :class="flashOk ? 'flash-ok' : 'flash-err'" data-testid="delivery-flash">{{ flash }}</p>

    <div v-if="snapshot" class="toolbar">
      <span class="mode-badge" :class="snapshot.mode === 'verified' ? 'mode-good' : 'mode-legacy'">
        当前入口：{{ snapshot.mode_label }}
      </span>
      <span class="muted">切换代次：{{ snapshot.generation }}</span>
      <button class="btn primary" data-testid="switch-delivery" :disabled="busy" @click="onSwitch">
        完成成果引用迁移
      </button>
      <button class="btn" data-testid="rollback-delivery" :disabled="busy" @click="onRollback">
        回退旧入口
      </button>
    </div>

    <div v-if="snapshot" class="project-grid">
      <article v-for="project in snapshot.projects" :key="project.key" class="project-card" :data-testid="`project-${project.key}`">
        <header>
          <h3>{{ project.name }}</h3>
          <span class="chip">{{ project.role }}</span>
        </header>
        <p class="muted">负责人：{{ project.leader }}　结题人：{{ project.concluder }}</p>
        <p class="qual-line">可使用资格：<strong>{{ project.qualification }}</strong></p>
        <p class="available" :data-testid="`available-${project.key}`">{{ project.available }}</p>
        <p class="pending-line" :data-testid="`pending-${project.key}`">
          待交付情况：{{ snapshot.pending[project.key] }}
        </p>

        <div class="claim-box">
          <label>
            <span>领取回执</span>
            <input v-model="receipts[project.key]" :data-testid="`receipt-${project.key}`"
                   :placeholder="`需写明实际使用${project.qualification}`" />
          </label>
          <button class="btn primary" :data-testid="`claim-${project.key}`" :disabled="busy"
                  @click="onClaim(project)">
            领取唯一纸质原件
          </button>
        </div>

        <div v-if="snapshot.mode === 'legacy'" class="legacy-box">
          <h4>旧项目登记入口：登记实际收到的复制件</h4>
          <label>
            <span>复制件编号</span>
            <input v-model="copies[project.key].no" :data-testid="`copy-no-${project.key}`" placeholder="例如 COPY-2026-001" />
          </label>
          <label>
            <span>送交人</span>
            <input v-model="copies[project.key].sender" :data-testid="`copy-sender-${project.key}`" placeholder="实际送交人" />
          </label>
          <button class="btn" :data-testid="`register-copy-${project.key}`" :disabled="busy"
                  @click="onRegisterCopy(project)">
            登记复制件
          </button>
        </div>

        <div class="conclude-box">
          <button class="btn primary" :data-testid="`conclude-${project.key}`" :disabled="busy"
                  @click="onConclude(project)">
            正式结题
          </button>
        </div>
      </article>
    </div>

    <div v-if="snapshot" class="panel">
      <h3>纸质交付台账</h3>
      <table class="data-table">
        <thead>
          <tr><th>编号</th><th>类型</th><th>所属项目</th><th>状态</th><th>领取/接收人</th><th>资格</th><th>回执</th><th>来源</th><th>区别于</th></tr>
        </thead>
        <tbody>
          <tr v-for="item in snapshot.deliveries" :key="item.id" :data-testid="`delivery-${item.id}`">
            <td>{{ item.deliverable_no }}</td>
            <td>{{ item.kind }}</td>
            <td>{{ projectName(item.project_key) }}</td>
            <td>{{ item.status }}</td>
            <td>{{ item.receiver || '—' }}</td>
            <td>{{ item.qualification || '—' }}</td>
            <td>{{ item.receipt || '—' }}</td>
            <td>{{ item.source || '—' }}{{ item.sender ? ` / 送交人 ${item.sender}` : '' }}</td>
            <td>{{ item.duplicate_of || '—' }}</td>
          </tr>
        </tbody>
      </table>
    </div>

    <div v-if="snapshot" class="panel">
      <h3>项目成果引用（可核实）</h3>
      <table class="data-table">
        <thead>
          <tr><th>成果</th><th>项目</th><th>关系</th><th>依据</th><th>可核实</th><th>说明</th></tr>
        </thead>
        <tbody>
          <tr v-for="ref in snapshot.references" :key="ref.id" :data-testid="`ref-${ref.id}`">
            <td>{{ outputTitle(ref.output_id) }}</td>
            <td>{{ projectName(ref.project_key) }}</td>
            <td>{{ ref.relation }}</td>
            <td>{{ ref.basis_kind }}{{ ref.basis_no ? ` ${ref.basis_no}` : '' }}</td>
            <td>{{ ref.verified ? '是' : '否' }}</td>
            <td>{{ ref.reason }}</td>
          </tr>
        </tbody>
      </table>
    </div>

    <div v-if="snapshot" class="panel">
      <h3>旧结题记录（按原文本保留）</h3>
      <label class="search-line">
        <span>按原文本查询</span>
        <input v-model="legacyKeyword" data-testid="legacy-keyword" placeholder="输入项目名、成果名、申请人或原文片段" />
      </label>
      <table class="data-table">
        <thead>
          <tr><th>项目</th><th>成果</th><th>申请人</th><th>原结题申请文本</th><th>状态</th><th>交付情况</th></tr>
        </thead>
        <tbody>
          <tr v-for="item in filteredLegacy" :key="item.id" :data-testid="`legacy-${item.id}`">
            <td>{{ item.project_name }}</td>
            <td>{{ item.output_title }}</td>
            <td>{{ item.applicant }}</td>
            <td>{{ item.original_text }}</td>
            <td>{{ item.status }}</td>
            <td>{{ item.delivery_status }}</td>
          </tr>
          <tr v-if="!filteredLegacy.length">
            <td colspan="6" class="empty-state">没有匹配的旧结题记录</td>
          </tr>
        </tbody>
      </table>
      <p class="muted">旧项目登记入口记录：{{ snapshot.legacy_project_entries.map((e) => `${e.project_name}(${e.status})`).join('；') }}</p>
    </div>

    <div v-if="snapshot" class="panel">
      <h3>结题依据快照（可回滚）</h3>
      <table class="data-table">
        <thead>
          <tr><th>项目</th><th>关系</th><th>依据文号</th><th>交付件</th><th>回执</th></tr>
        </thead>
        <tbody>
          <tr v-for="item in snapshot.conclusions" :key="item.project_key">
            <td>{{ item.project_name }}</td>
            <td>{{ item.relation }}</td>
            <td>{{ item.basis_kind }} {{ item.basis_no }}</td>
            <td>{{ item.deliverable_no }}（{{ item.delivery_kind }}）</td>
            <td>{{ item.receipt }}</td>
          </tr>
          <tr v-if="!snapshot.conclusions.length">
            <td colspan="5" class="empty-state">尚无新入口结题依据</td>
          </tr>
        </tbody>
      </table>
    </div>

    <div v-if="snapshot" class="panel">
      <h3>切换记录</h3>
      <ul class="audit-list">
        <li v-for="(item, i) in snapshot.switch_attempts" :key="i" :class="item.ok ? 'ok' : 'bad'">
          第 {{ item.generation }} 次 {{ item.ts }}：{{ item.ok ? '切换成功' : `切换失败（${item.issues.join('；')}）` }}
        </li>
        <li v-for="(item, i) in snapshot.audit.slice(0, 6)" :key="`a-${i}`" class="muted">
          {{ item.ts }} {{ item.action }}：{{ item.detail }}
        </li>
      </ul>
    </div>
  </section>
</template>

<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'

import {
  claimOriginal,
  concludeProject,
  loadDeliverySnapshot,
  registerDuplicate,
  rollbackDelivery,
  switchDelivery,
  type DeliveryProject,
  type DeliverySnapshot,
} from '@/api/delivery-service'

const snapshot = ref<DeliverySnapshot | null>(null)
const loading = ref(true)
const busy = ref(false)
const errorMessage = ref('')
const flash = ref('')
const flashOk = ref(true)
const legacyKeyword = ref('')
const receipts = reactive<Record<string, string>>({})
const copies = reactive<Record<string, { no: string; sender: string }>>({})

const filteredLegacy = computed(() => {
  if (!snapshot.value) return []
  const keyword = legacyKeyword.value.trim().toLowerCase()
  if (!keyword) return snapshot.value.legacy_conclusions
  return snapshot.value.legacy_conclusions.filter((item) =>
    `${item.project_name} ${item.output_title} ${item.applicant} ${item.original_text} ${item.delivery_status}`
      .toLowerCase()
      .includes(keyword),
  )
})

function projectName(key: string | null): string {
  if (!key) return '—'
  return snapshot.value?.projects.find((p) => p.key === key)?.name ?? key
}

function outputTitle(id: number): string {
  const output = snapshot.value?.outputs.find((o) => o.output_id === id)
  return output ? `《${output.title}》` : `成果#${id}`
}

function apply(result: { ok: boolean; message: string; snapshot?: DeliverySnapshot }) {
  flash.value = result.message
  flashOk.value = result.ok
  if (result.snapshot) snapshot.value = result.snapshot
}

async function reload() {
  loading.value = true
  errorMessage.value = ''
  try {
    snapshot.value = await loadDeliverySnapshot()
    for (const project of snapshot.value.projects) {
      receipts[project.key] ??= ''
      copies[project.key] ??= { no: '', sender: '' }
    }
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : '读取失败'
  } finally {
    loading.value = false
  }
}

async function guard(task: () => Promise<{ ok: boolean; message: string; snapshot?: DeliverySnapshot }>) {
  busy.value = true
  try {
    apply(await task())
  } catch (error) {
    flash.value = error instanceof Error ? error.message : '操作失败'
    flashOk.value = false
  } finally {
    busy.value = false
  }
}

const onSwitch = () => guard(switchDelivery)
const onRollback = () => guard(() => rollbackDelivery('人工回退：继续按旧入口查询'))
const onClaim = (project: DeliveryProject) =>
  guard(() => claimOriginal(project.key, project.qualification, receipts[project.key] || ''))
const onRegisterCopy = (project: DeliveryProject) => {
  const copy = copies[project.key]
  return guard(() => registerDuplicate(project.key, copy.no, copy.sender))
}
const onConclude = (project: DeliveryProject) => guard(() => concludeProject(project.key))

onMounted(reload)
</script>

<style scoped>
.toolbar { display: flex; align-items: center; gap: 12px; margin: 12px 0; flex-wrap: wrap; }
.mode-badge { padding: 4px 10px; border-radius: 12px; font-size: 12px; font-weight: 600; }
.mode-good { background: #dcfce7; color: #166534; }
.mode-legacy { background: #fef3c7; color: #92400e; }
.muted { color: #50665e; font-size: 12px; }
.flash-ok { color: #166534; }
.flash-err { color: #b42318; }
.project-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(340px, 1fr)); gap: 16px; margin: 16px 0; }
.project-card { background: #fff; border: 1px solid #cfdbd5; border-radius: 10px; padding: 16px; }
.project-card header { display: flex; justify-content: space-between; align-items: center; gap: 8px; }
.project-card h3 { margin: 0; font-size: 15px; }
.chip { background: #e6ede7; color: #175849; border-radius: 10px; padding: 2px 8px; font-size: 11px; }
.qual-line { font-size: 13px; }
.available { font-size: 13px; color: #175849; background: #f4f8f4; padding: 8px; border-radius: 6px; }
.pending-line { font-size: 12px; color: #92400e; }
.claim-box, .legacy-box, .conclude-box { margin-top: 10px; display: flex; flex-wrap: wrap; gap: 8px; align-items: flex-end; }
.claim-box label, .legacy-box label { display: flex; flex-direction: column; gap: 4px; font-size: 12px; flex: 1; min-width: 140px; }
.claim-box input, .legacy-box input { padding: 6px 8px; border: 1px solid #cfdbd5; border-radius: 6px; }
.legacy-box { border-top: 1px dashed #cfdbd5; padding-top: 10px; }
.legacy-box h4 { width: 100%; margin: 0 0 6px; font-size: 13px; }
.panel { background: #fff; border: 1px solid #cfdbd5; border-radius: 10px; padding: 16px; margin: 16px 0; }
.panel h3 { margin: 0 0 10px; font-size: 15px; }
.search-line { display: flex; gap: 8px; align-items: center; font-size: 12px; margin-bottom: 10px; }
.search-line input { flex: 1; padding: 6px 8px; border: 1px solid #cfdbd5; border-radius: 6px; }
.audit-list { margin: 0; padding-left: 18px; font-size: 12px; }
.audit-list .ok { color: #166534; }
.audit-list .bad { color: #b42318; }
</style>
