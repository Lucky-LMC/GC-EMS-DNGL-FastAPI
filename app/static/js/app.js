(function () {
  "use strict";

  const API = {
    login: "/api/auth/login",
    dashboard: "/api/dashboard/summary",
    spaces: "/api/spaces",
    energyTypes: "/api/energy-types",
    energyRates: "/api/energy-rates",
    equipmentTrees: "/api/equipment-trees",
    equipments: "/api/equipments",
    tags: "/api/tags",
    electricity: "/api/ems-data/electricity",
    monitoring: "/api/ems-data/monitoring-params",
    monitoringSummary: "/api/ems-data/monitoring-params/summary",
    ranking: "/api/statistics/energy-ranking",
    demand: "/api/statistics/demand-analysis",
    repairs: "/api/cmms/repair-orders",
    users: "/api/system/users",
    roles: "/api/system/roles",
    deviceHealth: "/api/device-health/summary",
    messages: "/api/messages/alerts",
    systemMonitor: "/api/system-monitor/summary",
    carbon: "/api/carbon/summary",
    photovoltaic: "/api/photovoltaic/summary",
  };

  const store = window.sessionStorage;
  const state = {
    token: store.getItem("ems_token") || "",
    user: readJson("ems_user"),
    page: "dashboard",
    modal: null,
    refs: { spaces: [], equipmentTrees: [], equipments: [], tags: [], energyTypes: [], roles: [] },
  };

  const els = {
    loginView: $("#loginView"),
    appView: $("#appView"),
    loginForm: $("#loginForm"),
    loginError: $("#loginError"),
    currentUser: $("#currentUser"),
    logoutBtn: $("#logoutBtn"),
    viewTitle: $("#viewTitle"),
    viewSubtitle: $("#viewSubtitle"),
    dashboardPage: $("#dashboardPage"),
    crudPage: $("#crudPage"),
    summaryPage: $("#summaryPage"),
    modalBackdrop: $("#modalBackdrop"),
    modalTitle: $("#modalTitle"),
    entityForm: $("#entityForm"),
    closeModalBtn: $("#closeModalBtn"),
    cancelModalBtn: $("#cancelModalBtn"),
    saveEntityBtn: $("#saveEntityBtn"),
    toast: $("#toast"),
  };

  const pageMeta = {
    dashboard: ["首页看板", "设备、能耗、监测与运维总览"],
    monitoring: ["监测参数", "点位状态、最新采集值和统计摘要"],
    ranking: ["能耗排名", "按设备或点位查看能耗 TopN"],
    demand: ["需量分析", "峰值需量、平均需量和负荷趋势"],
    spaces: ["区域信息", "园区、楼栋和区域层级管理"],
    energyTypes: ["能源分类", "能源编码、名称和单位维护"],
    energyRates: ["能源费率", "能源费率主档和时段价格维护"],
    equipmentTrees: ["设备分类", "设备分类树维护"],
    equipments: ["设备档案", "设备基础信息、区域和运行状态"],
    tags: ["设备点位", "点位编码、类型、单位和关联设备"],
    energy: ["能耗数据", "电量采集明细查询"],
    repairs: ["维修工单", "维修报修工单管理"],
    deviceHealth: ["设备健康", "设备在线、故障和健康概览"],
    messages: ["消息管理", "状态异常和数据离线提醒"],
    systemMonitor: ["系统监控", "系统环境、设备、点位和数据规模"],
    users: ["用户管理", "系统用户和角色绑定"],
    roles: ["角色管理", "系统角色和绑定数量"],
    carbon: ["节能减排", "按用电量估算碳排放"],
    photovoltaic: ["分布式光伏", "光伏设备和发电量概览"],
  };

  document.addEventListener("DOMContentLoaded", init);

  function init() {
    els.loginForm.addEventListener("submit", login);
    els.logoutBtn.addEventListener("click", logout);
    els.closeModalBtn.addEventListener("click", closeModal);
    els.cancelModalBtn.addEventListener("click", closeModal);
    els.saveEntityBtn.addEventListener("click", saveModal);
    $$(".nav-item").forEach((button) => button.addEventListener("click", () => setPage(button.dataset.page)));

    if (state.token) {
      showApp();
      bootstrap();
    } else {
      showLogin();
    }
  }

  async function login(event) {
    event.preventDefault();
    setError("");
    try {
      const data = await request(API.login, {
        method: "POST",
        body: JSON.stringify(formObject(els.loginForm)),
        skipAuth: true,
      });
      state.token = data.access_token;
      state.user = data.user;
      store.setItem("ems_token", state.token);
      store.setItem("ems_user", JSON.stringify(state.user));
      showApp();
      await bootstrap();
    } catch (error) {
      setError(error.message || "登录失败");
    }
  }

  function logout() {
    state.token = "";
    state.user = null;
    store.removeItem("ems_token");
    store.removeItem("ems_user");
    showLogin();
  }

  function showLogin() {
    els.loginView.classList.remove("hidden");
    els.appView.classList.add("hidden");
  }

  function showApp() {
    els.loginView.classList.add("hidden");
    els.appView.classList.remove("hidden");
    els.currentUser.textContent = state.user ? (state.user.real_name || state.user.username) : "已登录";
  }

  async function bootstrap() {
    await loadRefs();
    await setPage(state.page);
  }

  async function loadRefs() {
    const jobs = [
      request(API.spaces + "?page=1&page_size=200").then((d) => { state.refs.spaces = d.items || []; }),
      request(API.equipmentTrees + "?page=1&page_size=200").then((d) => { state.refs.equipmentTrees = d.items || []; }),
      request(API.equipments + "?page=1&page_size=200").then((d) => { state.refs.equipments = d.items || []; }),
      request(API.tags + "?page=1&page_size=200").then((d) => { state.refs.tags = d.items || []; }),
      request(API.energyTypes + "?page=1&page_size=200").then((d) => { state.refs.energyTypes = d.items || []; }),
      request(API.roles + "?page=1&page_size=200").then((d) => { state.refs.roles = d.items || []; }).catch(() => { state.refs.roles = []; }),
    ];
    await Promise.all(jobs);
  }

  async function setPage(page) {
    state.page = page;
    $$(".nav-item").forEach((button) => button.classList.toggle("active", button.dataset.page === page));
    els.viewTitle.textContent = pageMeta[page][0];
    els.viewSubtitle.textContent = pageMeta[page][1];
    hidePages();
    try {
      if (page === "dashboard") {
        els.dashboardPage.classList.add("active");
        await renderDashboard();
      } else if (tablePages().includes(page)) {
        els.crudPage.classList.add("active");
        await renderTablePage(page);
      } else {
        els.summaryPage.classList.add("active");
        await renderSummaryPage(page);
      }
    } catch (error) {
      activePage().innerHTML = `<div class="error-box">页面加载失败：${escapeHtml(error.message || "未知错误")}</div>`;
    }
  }

  function hidePages() {
    [els.dashboardPage, els.crudPage, els.summaryPage].forEach((page) => page.classList.remove("active"));
  }

  function activePage() {
    return [els.dashboardPage, els.crudPage, els.summaryPage].find((page) => page.classList.contains("active")) || els.summaryPage;
  }

  function tablePages() {
    return ["spaces", "energyTypes", "energyRates", "equipmentTrees", "equipments", "tags", "energy", "repairs", "users", "roles"];
  }

  async function renderDashboard() {
    const [dashboard, monitoring, health, messages] = await Promise.all([
      request(API.dashboard),
      request(API.monitoringSummary).catch(() => ({})),
      request(API.deviceHealth).catch(() => ({})),
      request(API.messages).catch(() => ({})),
    ]);
    const cards = [
      ["总用电量", formatNumber(dashboard.total_electricity), "kWh"],
      ["预估电费", formatNumber(dashboard.total_fee), "元"],
      ["设备数量", formatNumber(dashboard.equipment_count, 0), "台"],
      ["点位数量", formatNumber(dashboard.tag_count || monitoring.total_parameters, 0), "个"],
      ["在线点位", formatNumber(monitoring.active_parameters, 0), "个"],
      ["预警设备", formatNumber(health.warning_count, 0), "台"],
      ["消息提醒", formatNumber(messages.total, 0), "条"],
      ["需量峰值", formatNumber(dashboard.demand_peak), "kW"],
    ];
    const trend = dashboard.trend || [];
    const maxTrend = Math.max(...trend.map((item) => Number(item.value || 0)), 1);
    const ranking = dashboard.ranking || [];
    const maxRank = Math.max(...ranking.map((item) => Number(item.value || 0)), 1);
    els.dashboardPage.innerHTML = `
      <div class="stats-row">
        ${cards.map(([label, value, unit]) => metricCard(label, value, unit)).join("")}
      </div>
      <div class="dashboard-layout">
        <section class="card-panel" style="grid-column: span 1">
          <div class="panel-header">
            <h3>近 14 天能耗趋势</h3>
            <span class="subtitle">单位：kWh</span>
          </div>
          <div class="trend-chart" style="height:300px">
            ${trend.length ? trend.map((item) => `
              <div class="trend-bar-wrapper" title="${escapeHtml(item.day || "")}: ${formatNumber(item.value)} kWh">
                <div class="trend-fill" style="height:${Math.max(5, Number(item.value || 0) / maxTrend * 100)}%"></div>
                <div class="trend-label">${escapeHtml((item.day || "").slice(5))}</div>
              </div>
            `).join("") : empty("暂无趋势数据")}
          </div>
        </section>
        <div style="display:flex; flex-direction:column; gap:24px">
          <section class="card-panel">
            <div class="panel-header">
              <h3>设备能耗排名 (Top 10)</h3>
              <span class="subtitle">当前周期统计</span>
            </div>
            <div class="rank-list">
              ${ranking.length ? ranking.slice(0, 10).map((item, index) => rankingRow(index + 1, item.equipment_name || `设备 ${item.equipment_id}`, item.space_name || "未分配区域", item.value, maxRank)).join("") : empty("暂无排名数据")}
            </div>
          </section>
          <section class="card-panel">
            <div class="panel-header">
              <h3>设备运行概况</h3>
              <span class="subtitle">多维统计汇总</span>
            </div>
            <div class="status-grid">
              ${(dashboard.equipment_status || []).length ? dashboard.equipment_status.map((item) => `
                <div class="status-item">
                  <div class="status-label">
                    <span class="status-dot ${escapeHtml(item.status || "")}" style="background:var(--${item.status === 'running' ? 'success' : item.status === 'fault' ? 'danger' : 'border-strong'})"></span>
                    ${statusText(item.status)}
                  </div>
                  <strong style="font-size:18px">${item.count || 0}</strong>
                </div>
              `).join("") : empty("暂无设备状态数据")}
            </div>
          </section>
        </div>
      </div>
    `;
  }

  async function renderTablePage(page) {
    const config = getTableConfig(page);
    const result = await request(config.url());
    const rows = result.items || [];
    els.crudPage.innerHTML = `
      <div class="filter-card">
        ${config.filters ? config.filters() : ""}
        <button class="primary-btn" style="width:auto;margin-left:auto" type="button" data-action="search">查询数据</button>
        <button class="ghost-btn" style="width:auto" type="button" data-action="reset">重置</button>
        ${config.create ? '<button class="primary-btn" style="width:auto;background:var(--success)" type="button" data-action="create">新增记录</button>' : ""}
      </div>
      ${config.note ? `<div class="page-note">${config.note}</div>` : ""}
      <div class="table-panel">
        <table class="data-table">
          <thead><tr>${config.columns.map((column) => `<th>${column.label}</th>`).join("")}<th class="action-col" style="text-align:right">操作</th></tr></thead>
          <tbody>
            ${rows.length ? rows.map((row) => tableRow(config, row)).join("") : `<tr><td colspan="${config.columns.length + 1}" class="empty-state">${config.empty || "暂无匹配数据"}</td></tr>`}
          </tbody>
        </table>
      </div>
      <div class="pager"><span>条目共计 ${result.total || rows.length} 项</span></div>
    `;
    els.crudPage.querySelector("[data-action='search']").addEventListener("click", () => renderTablePage(page));
    els.crudPage.querySelector("[data-action='reset']").addEventListener("click", () => {
      els.crudPage.querySelectorAll("input, select").forEach((field) => { field.value = ""; });
      renderTablePage(page);
    });
    if (config.create) {
      els.crudPage.querySelector("[data-action='create']").addEventListener("click", () => openModal(page, "create"));
    }
    els.crudPage.querySelectorAll("[data-row-action]").forEach((button) => {
      button.addEventListener("click", async () => {
        const row = rows.find((item) => String(item.id) === button.dataset.id);
        if (!row) return;
        if (button.dataset.rowAction === "edit") {
          openModal(page, "edit", row);
        } else {
          const label = row.name || row.title || row.username || row.code || row.order_no || row.id;
          if (!window.confirm(`确认删除「${label}」？`)) return;
          await request(config.itemUrl(row.id), { method: "DELETE" });
          toast("删除成功");
          await loadRefs();
          await renderTablePage(page);
        }
      });
    });
  }

  function tableRow(config, row) {
    return `
      <tr>
        ${config.columns.map((column) => `<td>${column.render ? column.render(row) : escapeHtml(value(row[column.key]))}</td>`).join("")}
        <td style="text-align:right">
          <div class="action-btns" style="justify-content:flex-end">
            ${config.edit ? `<button class="btn-sm edit" type="button" data-row-action="edit" data-id="${row.id}">编辑</button>` : ""}
            ${config.remove ? `<button class="btn-sm delete" type="button" data-row-action="delete" data-id="${row.id}">删除</button>` : ""}
          </div>
        </td>
      </tr>
    `;
  }

  function getTableConfig(page) {
    const filters = () => readFilters();
    const common = {
      spaces: {
        url: () => API.spaces + query({ page: 1, page_size: 100, ...filters() }),
        itemUrl: (id) => `${API.spaces}/${id}`,
        filters: () => inputFilter("keyword", "区域名称"),
        columns: [
          col("name", "区域名称"),
          { label: "上级区域", render: (row) => escapeHtml(row.parent_name || "-") },
          col("equipment_count", "设备数量"),
        ],
        create: true, edit: true, remove: true,
      },
      energyTypes: {
        url: () => API.energyTypes + query({ page: 1, page_size: 100, ...filters() }),
        itemUrl: (id) => `${API.energyTypes}/${id}`,
        filters: () => inputFilter("keyword", "编码 / 名称"),
        columns: [col("code", "编码"), col("name", "名称"), col("unit", "单位"), col("rate_count", "关联费率")],
        create: true, edit: true, remove: true,
      },
      energyRates: {
        url: () => API.energyRates + query({ page: 1, page_size: 100, ...filters() }),
        itemUrl: (id) => `${API.energyRates}/${id}`,
        filters: () => inputFilter("keyword", "费率名称"),
        columns: [
          col("name", "费率名称"),
          col("energy_type_code", "能源类型"),
          col("unit", "单位"),
          { label: "时段明细", render: (row) => `${(row.details || []).length} 条` },
        ],
        note: "费率主档可维护，创建时默认生成平段价格。",
        create: true, edit: true, remove: true,
      },
      equipmentTrees: {
        url: () => API.equipmentTrees + query({ page: 1, page_size: 100, ...filters() }),
        itemUrl: (id) => `${API.equipmentTrees}/${id}`,
        filters: () => inputFilter("keyword", "分类名称"),
        columns: [col("name", "分类名称"), { label: "父级 ID", render: (row) => escapeHtml(row.parent_id || "-") }],
        create: true, edit: true, remove: true,
      },
      equipments: {
        url: () => API.equipments + query({ page: 1, page_size: 100, ...filters() }),
        itemUrl: (id) => `${API.equipments}/${id}`,
        filters: () => `
          ${inputFilter("keyword", "设备编号 / 名称")}
          <label><span>状态</span><select name="status"><option value="">全部</option><option value="running">运行</option><option value="stopped">停机</option><option value="fault">故障</option><option value="maintenance">检修</option></select></label>
        `,
        columns: [
          col("code", "设备编号"),
          col("name", "设备名称"),
          { label: "分类", render: (row) => escapeHtml(row.equipment_tree_name || "-") },
          { label: "区域", render: (row) => escapeHtml(row.space_name || "-") },
          { label: "状态", render: (row) => statusBadge(row.status) },
        ],
        create: true, edit: true, remove: true,
      },
      tags: {
        url: () => API.tags + query({ page: 1, page_size: 100, ...filters() }),
        itemUrl: (id) => `${API.tags}/${id}`,
        filters: () => `
          ${inputFilter("keyword", "点位编号 / 名称")}
          ${selectFilter("equipment_id", "设备", [["", "全部设备"]].concat(state.refs.equipments.map((item) => [item.id, item.name])))}
        `,
        columns: [col("code", "点位编号"), col("name", "点位名称"), col("tag_type", "类型"), col("unit", "单位"), col("equipment_name", "设备")],
        create: true, edit: true, remove: true,
      },
      energy: {
        url: () => API.electricity + query({ page: 1, page_size: 100, ...filters() }),
        itemUrl: () => "",
        filters: () => `${selectFilter("equipment_id", "设备", [["", "全部设备"]].concat(state.refs.equipments.map((item) => [item.id, item.name])))}`,
        columns: [
          { label: "采集时间", render: (row) => escapeHtml(formatDate(row.log_time)) },
          col("equipment_name", "设备"),
          col("tag_name", "点位"),
          { label: "采集值", render: (row) => `${formatNumber(row.tag_value)} kWh` },
        ],
        note: "当前演示数据以电量采集为主。",
        create: false, edit: false, remove: false,
      },
      repairs: {
        url: () => API.repairs + query({ page: 1, page_size: 100, ...filters() }),
        itemUrl: (id) => `${API.repairs}/${id}`,
        filters: () => `${inputFilter("keyword", "工单号 / 标题")}${selectFilter("status", "状态", [["", "全部"], ["pending", "待处理"], ["in_progress", "处理中"], ["completed", "已完成"]])}`,
        columns: [col("order_no", "工单号"), col("title", "标题"), col("equipment_name", "设备"), col("priority", "优先级"), { label: "状态", render: (row) => statusBadge(row.status) }],
        create: true, edit: true, remove: true,
      },
      users: {
        url: () => API.users + query({ page: 1, page_size: 100, ...filters() }),
        itemUrl: (id) => `${API.users}/${id}`,
        filters: () => inputFilter("keyword", "账号 / 姓名"),
        columns: [
          col("username", "账号"),
          col("real_name", "姓名"),
          { label: "启用", render: (row) => row.is_active ? "是" : "否" },
          { label: "角色", render: (row) => escapeHtml((row.role_names || []).join("、") || "-") },
        ],
        create: true, edit: true, remove: true,
      },
      roles: {
        url: () => API.roles + query({ page: 1, page_size: 100, ...filters() }),
        itemUrl: (id) => `${API.roles}/${id}`,
        filters: () => inputFilter("keyword", "编码 / 名称"),
        columns: [col("code", "编码"), col("name", "名称"), { label: "启用", render: (row) => row.is_active ? "是" : "否" }, col("user_count", "绑定用户")],
        create: true, edit: true, remove: true,
      },
    };
    return common[page];
  }

  async function renderSummaryPage(page) {
    const content = await getSummaryContent(page);
    els.summaryPage.innerHTML = content;
  }

  async function getSummaryContent(page) {
    if (page === "monitoring") {
      const [summary, list] = await Promise.all([request(API.monitoringSummary), request(API.monitoring + "?page=1&page_size=20")]);
      return `
        <div class="metric-grid compact-grid">
          ${metricCard("点位总数", summary.total_parameters || 0, "个")}
          ${metricCard("在线点位", summary.active_parameters || 0, "个")}
          ${metricCard("离线点位", summary.offline_parameters || 0, "个")}
          ${metricCard("周期记录", summary.period_records || 0, "条")}
        </div>
        ${listPanel("监测参数清单", (list.items || []).map((item) => [item.name, `${item.equipment_name || "-"} / ${item.tag_type}`, item.latest_value == null ? "-" : `${item.latest_value} ${item.unit || ""}`]))}
      `;
    }
    if (page === "ranking") {
      const data = await request(API.ranking + "?ranking_type=equipment&limit=20");
      return listPanel("能耗排名", (data.items || data.ranking || []).map((item) => [item.equipment_name || item.tag_name || "-", item.space_name || "未分配区域", `${formatNumber(item.metric_value)} kWh`]));
    }
    if (page === "demand") {
      const data = await request(API.demand + "?granularity=day");
      return `
        <div class="metric-grid compact-grid">
          ${metricCard("峰值需量", formatNumber(data.peak_demand), "kW")}
          ${metricCard("平均需量", formatNumber(data.average_demand), "kW")}
          ${metricCard("负荷率", formatNumber((data.load_factor || 0) * 100), "%")}
          ${metricCard("采样数", data.sample_count || 0, "条")}
        </div>
        ${listPanel("需量趋势", (data.trend || []).map((item) => [item.bucket, `平均 ${formatNumber(item.average_demand)} kW`, `${formatNumber(item.peak_demand)} kW`]))}
      `;
    }
    if (page === "deviceHealth") {
      const summary = await request(API.deviceHealth);
      return `
        <div class="stats-row" style="margin-bottom:24px">
          ${metricCard("设备总数", summary.equipment_count || 0, "台")}
          ${metricCard("健康设备", summary.healthy_count || 0, "台")}
          ${metricCard("预警设备", summary.warning_count || 0, "台")}
          ${metricCard("监控覆盖", "100", "%")}
        </div>
        ${listPanel("健康监测清单", (summary.items || []).map((item) => [item.equipment_name, `当前状态：${statusText(item.status)}`, `健康得分：${item.health_score}`]))}
      `;
    }
    if (page === "messages") {
      const data = await request(API.messages);
      return `
        <div class="metric-grid compact-grid">
          ${metricCard("消息总数", data.total || 0, "条")}
          ${metricCard("高优先级", data.high_count || 0, "条")}
          ${metricCard("中优先级", data.medium_count || 0, "条")}
        </div>
        ${listPanel("消息列表", (data.items || []).map((item) => [item.title, `分类：${item.category} / 等级：${item.level}`, item.status || formatDate(item.latest_data_time) || "-"]))}
      `;
    }
    if (page === "systemMonitor") {
      const data = await request(API.systemMonitor);
      return `
        <div class="metric-grid compact-grid">
          ${metricCard("环境", data.environment || "-", "")}
          ${metricCard("设备数", data.equipment_count || 0, "台")}
          ${metricCard("点位数", data.tag_count || 0, "个")}
          ${metricCard("数据量", data.data_count || 0, "条")}
        </div>
        <section class="panel"><div class="panel-head"><h3>系统概况</h3><span>运行摘要</span></div>
          <ul class="bullet-list"><li>应用名称：${escapeHtml(data.app_name || "-")}</li><li>最近数据时间：${escapeHtml(formatDate(data.latest_data_time) || "-")}</li><li>接口文档：${data.docs_enabled ? "开启" : "关闭"}</li></ul>
        </section>
      `;
    }
    if (page === "carbon") {
      const data = await request(API.carbon);
      return `<div class="metric-grid compact-grid">${metricCard("累计用电", formatNumber(data.total_electricity), "kWh")}${metricCard("排放因子", data.emission_factor, "kgCO2/kWh")}${metricCard("估算碳排", formatNumber(data.estimated_carbon_emission), data.unit || "kgCO2")}</div>`;
    }
    if (page === "photovoltaic") {
      const data = await request(API.photovoltaic);
      return `<div class="metric-grid compact-grid">${metricCard("电站数", data.station_count || 0, "座")}${metricCard("设备数", data.equipment_count || 0, "台")}${metricCard("总发电量", formatNumber(data.total_generation), data.unit || "kWh")}</div>${listPanel("光伏设备", (data.items || []).map((item) => [item.equipment_name, `设备 ID：${item.equipment_id}`, "已接入"]))}`;
    }
    return `<section class="panel">${empty("暂无数据")}</section>`;
  }

  function openModal(page, mode, record) {
    const form = getFormConfig(page, mode, record || {});
    state.modal = { page, mode, record, save: form.save };
    els.modalTitle.textContent = form.title;
    els.entityForm.innerHTML = form.html;
    els.modalBackdrop.classList.remove("hidden");
  }

  async function saveModal() {
    if (!state.modal) return;
    try {
      await state.modal.save(formObject(els.entityForm));
      closeModal();
      toast("保存成功");
      await loadRefs();
      await setPage(state.page);
    } catch (error) {
      toast(error.message || "保存失败", true);
    }
  }

  function closeModal() {
    state.modal = null;
    els.entityForm.innerHTML = "";
    els.modalBackdrop.classList.add("hidden");
  }

  function getFormConfig(page, mode, record) {
    const saveTo = (baseUrl, fields, nullable = []) => async (raw) => {
      const payload = normalizePayload(raw, fields, nullable);
      const url = mode === "create" ? baseUrl : `${baseUrl}/${record.id}`;
      await request(url, { method: mode === "create" ? "POST" : "PUT", body: JSON.stringify(payload) });
    };
    const configs = {
      spaces: {
        title: mode === "create" ? "新增区域" : "编辑区域",
        html: `${inputField("name", "区域名称", record.name, true)}${selectField("parent_id", "上级区域", [["", "无"]].concat(state.refs.spaces.filter((item) => item.id !== record.id).map((item) => [item.id, item.name])), record.parent_id)}${inputField("remark", "备注", record.remark, false, "full")}`,
        save: saveTo(API.spaces, ["name", "parent_id", "remark"], ["parent_id"]),
      },
      energyTypes: {
        title: mode === "create" ? "新增能源分类" : "编辑能源分类",
        html: `${inputField("code", "编码", record.code, true)}${inputField("name", "名称", record.name, true)}${inputField("unit", "单位", record.unit, true)}${inputField("remark", "备注", record.remark, false, "full")}`,
        save: saveTo(API.energyTypes, ["code", "name", "unit", "remark"]),
      },
      equipmentTrees: {
        title: mode === "create" ? "新增设备分类" : "编辑设备分类",
        html: `${inputField("name", "分类名称", record.name, true)}${selectField("parent_id", "父级分类", [["", "无"]].concat(state.refs.equipmentTrees.filter((item) => item.id !== record.id).map((item) => [item.id, item.name])), record.parent_id)}${inputField("remark", "备注", record.remark, false, "full")}`,
        save: saveTo(API.equipmentTrees, ["name", "parent_id", "remark"], ["parent_id"]),
      },
      equipments: {
        title: mode === "create" ? "新增设备" : "编辑设备",
        html: `${inputField("code", "设备编号", record.code, true)}${inputField("name", "设备名称", record.name, true)}${selectField("equipment_tree_id", "设备分类", [["", "未设置"]].concat(state.refs.equipmentTrees.map((item) => [item.id, item.name])), record.equipment_tree_id)}${selectField("space_id", "所属区域", [["", "未设置"]].concat(state.refs.spaces.map((item) => [item.id, item.name])), record.space_id)}${selectField("status", "状态", [["running", "运行"], ["stopped", "停机"], ["fault", "故障"], ["maintenance", "检修"]], record.status || "running")}${inputField("location", "位置说明", record.location)}${inputField("remark", "备注", record.remark, false, "full")}`,
        save: saveTo(API.equipments, ["code", "name", "equipment_tree_id", "space_id", "status", "location", "remark"], ["equipment_tree_id", "space_id"]),
      },
      tags: {
        title: mode === "create" ? "新增点位" : "编辑点位",
        html: `${inputField("code", "点位编号", record.code, true)}${inputField("name", "点位名称", record.name, true)}${selectField("equipment_id", "所属设备", state.refs.equipments.map((item) => [item.id, item.name]), record.equipment_id)}${selectField("tag_type", "点位类型", [["current", "电流"], ["voltage", "电压"], ["power", "功率"], ["demand", "需量"], ["electricity", "电量"]], record.tag_type || "electricity")}${inputField("unit", "单位", record.unit)}${inputField("remark", "备注", record.remark, false, "full")}`,
        save: saveTo(API.tags, ["code", "name", "equipment_id", "tag_type", "unit", "remark"]),
      },
      repairs: {
        title: mode === "create" ? "新增维修工单" : "编辑维修工单",
        html: `${inputField("order_no", "工单号", record.order_no, true)}${inputField("title", "标题", record.title, true)}${selectField("equipment_id", "设备", state.refs.equipments.map((item) => [item.id, item.name]), record.equipment_id)}${selectField("space_id", "区域", [["", "自动继承设备区域"]].concat(state.refs.spaces.map((item) => [item.id, item.name])), record.space_id)}${selectField("priority", "优先级", [["low", "低"], ["medium", "中"], ["high", "高"]], record.priority || "medium")}${selectField("status", "状态", [["pending", "待处理"], ["in_progress", "处理中"], ["completed", "已完成"]], record.status || "pending")}${inputField("reported_by", "报修人", record.reported_by)}${inputField("assignee_name", "处理人", record.assignee_name)}${inputField("description", "描述", record.description, false, "full")}`,
        save: saveTo(API.repairs, ["order_no", "title", "equipment_id", "space_id", "priority", "status", "reported_by", "assignee_name", "description"], ["space_id"]),
      },
      users: {
        title: mode === "create" ? "新增用户" : "编辑用户",
        html: `${inputField("username", "账号", record.username, true)}${inputField("real_name", "姓名", record.real_name)}${selectField("is_active", "启用", [["true", "是"], ["false", "否"]], record.is_active === false ? "false" : "true")}${inputField("password", mode === "create" ? "密码" : "新密码（可选）", "", mode === "create")}${selectField("role_id", "角色", [["", "不绑定"]].concat(state.refs.roles.map((item) => [item.id, item.name])), record.role_ids?.[0] || "")}${inputField("remark", "备注", record.remark, false, "full")}`,
        save: async (raw) => {
          const roleId = raw.role_id;
          delete raw.role_id;
          raw.is_active = raw.is_active === "true";
          if (!raw.password) delete raw.password;
          const user = await request(mode === "create" ? API.users : `${API.users}/${record.id}`, { method: mode === "create" ? "POST" : "PUT", body: JSON.stringify(raw) });
          if (roleId) await request(`${API.users}/${user.id || record.id}/roles`, { method: "PUT", body: JSON.stringify({ role_ids: [Number(roleId)] }) });
        },
      },
      roles: {
        title: mode === "create" ? "新增角色" : "编辑角色",
        html: `${inputField("code", "编码", record.code, true)}${inputField("name", "名称", record.name, true)}${selectField("is_active", "启用", [["true", "是"], ["false", "否"]], record.is_active === false ? "false" : "true")}${inputField("remark", "备注", record.remark, false, "full")}`,
        save: async (raw) => {
          raw.is_active = raw.is_active === "true";
          await request(mode === "create" ? API.roles : `${API.roles}/${record.id}`, { method: mode === "create" ? "POST" : "PUT", body: JSON.stringify(raw) });
        },
      },
      energyRates: {
        title: mode === "create" ? "新增能源费率" : "编辑能源费率",
        html: `${inputField("name", "费率名称", record.name, true)}${inputField("energy_type_code", "能源类型", record.energy_type_code || "electricity", true)}${inputField("unit", "单位", record.unit || "kWh", true)}${inputField("valid_from", "开始日期", record.valid_from)}${inputField("valid_to", "结束日期", record.valid_to)}${mode === "create" ? inputField("default_price", "默认平段单价", "0.65", true) : '<label class="full"><span>明细说明</span><div class="field-note">编辑模式暂不调整时段明细。</div></label>'}`,
        save: async (raw) => {
          const payload = normalizePayload(raw, ["name", "energy_type_code", "unit", "valid_from", "valid_to", "default_price"], ["valid_from", "valid_to"]);
          if (mode === "create") {
            payload.details = [{ period_type: "flat", start_time: "00:00", end_time: "23:59", price: Number(payload.default_price || 0) }];
            delete payload.default_price;
          }
          await request(mode === "create" ? API.energyRates : `${API.energyRates}/${record.id}`, { method: mode === "create" ? "POST" : "PUT", body: JSON.stringify(payload) });
        },
      },
    };
    return configs[page];
  }

  async function request(url, options = {}) {
    const headers = { Accept: "application/json" };
    if (options.body) headers["Content-Type"] = "application/json";
    if (state.token && !options.skipAuth) headers.Authorization = `Bearer ${state.token}`;
    const response = await fetch(url, { method: options.method || "GET", headers, body: options.body });
    const text = await response.text();
    const payload = text ? JSON.parse(text) : {};
    if (!response.ok) throw new Error(payload.message || payload.detail || `请求失败：${response.status}`);
    if (Object.prototype.hasOwnProperty.call(payload, "code") && payload.code !== 0) throw new Error(payload.message || "接口返回错误");
    return Object.prototype.hasOwnProperty.call(payload, "data") ? payload.data : payload;
  }

  function readFilters() {
    const values = {};
    els.crudPage.querySelectorAll("input[name], select[name]").forEach((field) => {
      if (field.value !== "") values[field.name] = field.value;
    });
    return values;
  }

  function normalizePayload(raw, fields, nullable = []) {
    const payload = {};
    fields.forEach((field) => {
      if (raw[field] !== undefined) payload[field] = raw[field];
    });
    nullable.forEach((field) => {
      if (payload[field] === "") delete payload[field];
    });
    ["parent_id", "equipment_tree_id", "space_id", "equipment_id"].forEach((field) => {
      if (payload[field] !== undefined && payload[field] !== "") payload[field] = Number(payload[field]);
    });
    return payload;
  }

  function formObject(form) {
    const data = {};
    new FormData(form).forEach((value, key) => { data[key] = typeof value === "string" ? value.trim() : value; });
    return data;
  }

  function inputFilter(name, placeholder) {
    return `<div class="filter-item"><label>${escapeHtml(placeholder)}</label><input name="${name}" class="control" placeholder="请输入..."></div>`;
  }

  function selectFilter(name, label, options) {
    return `<div class="filter-item"><label>${escapeHtml(label)}</label><select name="${name}" class="control">${options.map(([value, text]) => `<option value="${escapeHtml(value)}">${escapeHtml(text)}</option>`).join("")}</select></div>`;
  }

  function inputField(name, label, valueText, required, className) {
    return `<div class="form-group ${className || ""}"> <label>${escapeHtml(label)}</label><input name="${name}" class="form-control" value="${escapeHtml(value(valueText))}" ${required ? "required" : ""}></div>`;
  }

  function selectField(name, label, options, selected) {
    return `<div class="form-group"><label>${escapeHtml(label)}</label><select name="${name}" class="form-control">${options.map(([optionValue, text]) => `<option value="${escapeHtml(optionValue)}" ${String(optionValue) === String(selected || "") ? "selected" : ""}>${escapeHtml(text)}</option>`).join("")}</select></div>`;
  }

  function col(key, label) {
    return { key, label };
  }

  function metricCard(label, displayValue, unit) {
    return `<article class="stat-card"><span class="label">${escapeHtml(label)}</span><strong class="value">${escapeHtml(displayValue)}</strong><em class="unit">${escapeHtml(unit || "")}</em></article>`;
  }

  function rankingRow(rank, title, subtitle, amount, max) {
    const percent = Math.max(3, Number(amount || 0) / max * 100);
    return `<div class="rank-item"><div class="rank-num">${rank}</div><div class="rank-bar-wrap"><div class="rank-name">${escapeHtml(title)}</div><div class="rank-bar"><div class="rank-fill" style="width:${percent}%"></div></div></div><div class="rank-val">${formatNumber(amount)}</div></div>`;
  }

  function listPanel(title, rows) {
    return `<section class="card-panel"><div class="panel-header"><h3>${escapeHtml(title)}</h3><span class="subtitle">实时数据摘要</span></div><div class="rank-list">${rows.length ? rows.map(([titleText, subtitle, amount], index) => summaryRow(index + 1, titleText, subtitle, amount)).join("") : empty("暂无数据")}</div></section>`;
  }

  function summaryRow(rank, title, subtitle, amount) {
    return `<div class="rank-item" style="background:transparent; border-bottom:1px solid var(--border-light); border-radius:0"> <div class="rank-num" style="opacity:0.6">${rank}</div><div class="rank-bar-wrap"><div class="rank-name">${escapeHtml(title)}</div><div class="subtitle" style="font-size:11px; opacity:0.6">${escapeHtml(subtitle)}</div></div><div class="rank-val">${escapeHtml(value(amount) || "-")}</div></div>`;
  }

  function statusBadge(status) {
    return `<span class="pill ${escapeHtml(status || "")}">${escapeHtml(statusText(status))}</span>`;
  }

  function statusText(status) {
    return { running: "运行", stopped: "停机", fault: "故障", maintenance: "检修", pending: "待处理", in_progress: "处理中", completed: "已完成", online: "在线", offline: "离线" }[status] || status || "-";
  }

  function query(params) {
    const search = new URLSearchParams();
    Object.keys(params).forEach((key) => {
      if (params[key] !== "" && params[key] !== undefined && params[key] !== null) search.set(key, params[key]);
    });
    const text = search.toString();
    return text ? `?${text}` : "";
  }

  function toast(message, isError) {
    els.toast.textContent = message;
    els.toast.classList.remove("hidden");
    els.toast.classList.toggle("error", Boolean(isError));
    clearTimeout(toast.timer);
    toast.timer = setTimeout(() => els.toast.classList.add("hidden"), 2600);
  }

  function setError(message) {
    els.loginError.textContent = message || "";
    els.loginError.classList.toggle("hidden", !message);
  }

  function formatDate(input) {
    if (!input) return "";
    return String(input).replace("T", " ").replace("Z", "");
  }

  function formatNumber(input, digits = 2) {
    const number = Number(input || 0);
    return Number.isFinite(number) ? number.toLocaleString("zh-CN", { maximumFractionDigits: digits }) : "0";
  }

  function empty(text) {
    return `<div class="empty-state">${escapeHtml(text)}</div>`;
  }

  function value(input) {
    return input === null || input === undefined ? "" : String(input);
  }

  function readJson(key) {
    try {
      const text = store.getItem(key);
      return text ? JSON.parse(text) : null;
    } catch {
      return null;
    }
  }

  function escapeHtml(input) {
    return value(input).replace(/[&<>"']/g, (char) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#039;" }[char]));
  }

  function $(selector) {
    return document.querySelector(selector);
  }

  function $$(selector) {
    return Array.from(document.querySelectorAll(selector));
  }
})();
