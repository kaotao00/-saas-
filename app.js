const storage = {
  get token() {
    return window.localStorage.getItem("nimbus-token") || "";
  },
  set token(value) {
    if (value) {
      window.localStorage.setItem("nimbus-token", value);
      return;
    }

    window.localStorage.removeItem("nimbus-token");
  }
};

const state = {
  session: null,
  blogs: [],
  cases: [],
  dashboard: null
};

const showToast = (message) => {
  const toast = document.createElement("div");
  toast.className = "toast";
  toast.textContent = message;
  document.body.appendChild(toast);

  window.setTimeout(() => {
    toast.remove();
  }, 2200);
};

const apiFetch = async (path, options = {}) => {
  const headers = new Headers(options.headers || {});

  if (!headers.has("Content-Type") && options.body) {
    headers.set("Content-Type", "application/json");
  }

  if (storage.token) {
    headers.set("Authorization", `Bearer ${storage.token}`);
  }

  const response = await window.fetch(path, { ...options, headers });
  const contentType = response.headers.get("content-type") || "";
  const payload = contentType.includes("application/json") ? await response.json() : null;

  if (!response.ok) {
    throw new Error(payload?.detail || "请求失败");
  }

  return payload;
};

const splitMetric = (metric) => {
  const parts = String(metric).split(" ");
  return {
    primary: parts[0],
    secondary: parts.slice(1).join(" ")
  };
};

const renderPills = (container, items, active, onClick) => {
  if (!container) {
    return;
  }

  container.innerHTML = items.map((item) => `
    <button class="filter-pill${item === active ? " active" : ""}" type="button" data-value="${item}">${item}</button>
  `).join("");

  container.querySelectorAll("button").forEach((button) => {
    button.addEventListener("click", () => onClick(button.dataset.value));
  });
};

const setupCounters = () => {
  const counters = document.querySelectorAll("[data-count]");

  const animateCounter = (element) => {
    const target = Number(element.dataset.count);
    const duration = 1400;
    const start = performance.now();

    const update = (now) => {
      const progress = Math.min((now - start) / duration, 1);
      const eased = 1 - Math.pow(1 - progress, 3);
      const value = target % 1 === 0 ? Math.round(target * eased) : (target * eased).toFixed(1);

      element.textContent = `${value}${target === 92 ? "%" : target === 37 ? "%" : ""}`;

      if (progress < 1) {
        requestAnimationFrame(update);
      }
    };

    requestAnimationFrame(update);
  };

  if (!("IntersectionObserver" in window)) {
    counters.forEach(animateCounter);
    return;
  }

  const observer = new IntersectionObserver((entries, obs) => {
    entries.forEach((entry) => {
      if (!entry.isIntersecting) {
        return;
      }

      animateCounter(entry.target);
      obs.unobserve(entry.target);
    });
  }, { threshold: 0.7 });

  counters.forEach((counter) => observer.observe(counter));
};

const loadSession = async () => {
  if (!storage.token) {
    return null;
  }

  try {
    state.session = await apiFetch("/api/auth/session");
    return state.session;
  } catch {
    storage.token = "";
    state.session = null;
    return null;
  }
};

const setupForms = () => {
  const forms = document.querySelectorAll(".cta-form, .demo-form");

  forms.forEach((form) => {
    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      const button = form.querySelector("button");

      if (!button) {
        return;
      }

      const originalText = button.textContent;
      button.disabled = true;

      try {
        if (form.classList.contains("login-form")) {
          const email = form.querySelector('input[type="email"]')?.value.trim() || "";
          const password = form.querySelector('input[type="password"]')?.value || "";
          button.textContent = "登录中...";

          const payload = await apiFetch("/api/auth/login", {
            method: "POST",
            body: JSON.stringify({ email, password })
          });

          storage.token = payload.token;
          state.session = payload.user;
          window.location.href = "dashboard.html";
          return;
        }

        const payload = Object.fromEntries(new FormData(form).entries());
        button.textContent = "提交中...";
        await apiFetch("/api/leads", {
          method: "POST",
          body: JSON.stringify({
            ...payload,
            source: window.location.pathname.split("/").pop() || "index.html"
          })
        });

        button.textContent = "已提交";
        showToast("线索已提交到真实后端");
        form.reset();
      } catch (error) {
        button.textContent = originalText;
        showToast(error.message || "提交失败");
      } finally {
        window.setTimeout(() => {
          button.textContent = originalText;
          button.disabled = false;
        }, 1200);
      }
    });
  });
};

const renderBlogPrototype = async () => {
  const grid = document.querySelector("#blog-grid");
  const detail = document.querySelector("#blog-detail");
  const filters = document.querySelector("#blog-filters");

  if (!grid || !detail || !filters) {
    return;
  }

  const payload = await apiFetch("/api/blogs");
  state.blogs = payload.items;

  let activeFilter = "All";
  let activeId = state.blogs[0]?.slug;
  const tags = ["All", ...new Set(state.blogs.map((item) => item.tag))];

  const updateDetail = (article) => {
    detail.innerHTML = `
      <div class="detail-meta">
        <span class="section-kicker">${article.tag}</span>
        <span class="tiny-pill">${article.fit}</span>
      </div>
      <h3>${article.title}</h3>
      <p>${article.summary}</p>
      <ul class="detail-list">
        ${article.body.map((item) => `<li>${item}</li>`).join("")}
      </ul>
    `;
  };

  const render = () => {
    const filtered = activeFilter === "All"
      ? state.blogs
      : state.blogs.filter((article) => article.tag === activeFilter);
    const current = filtered.find((item) => item.slug === activeId) || filtered[0];

    grid.innerHTML = filtered.map((article, index) => `
      <article class="blog-card${index === 0 && activeFilter === "All" ? " blog-card-featured" : ""} reveal-up${article.slug === current.slug ? " active-card" : ""}" data-id="${article.slug}">
        <span class="section-kicker">${article.tag}</span>
        <h3>${article.title}</h3>
        <p>${article.summary}</p>
      </article>
    `).join("");

    grid.querySelectorAll(".blog-card").forEach((card) => {
      card.addEventListener("click", () => {
        activeId = card.dataset.id;
        render();
      });
    });

    if (current) {
      updateDetail(current);
    }
  };

  const updateFilters = (value) => {
    activeFilter = value;
    activeId = state.blogs[0]?.slug;
    renderPills(filters, tags, activeFilter, updateFilters);
    render();
  };

  renderPills(filters, tags, activeFilter, updateFilters);
  render();
};

const renderCasePrototype = async () => {
  const list = document.querySelector("#case-list");
  const detail = document.querySelector("#case-detail");
  const filters = document.querySelector("#case-filters");

  if (!list || !detail || !filters) {
    return;
  }

  const payload = await apiFetch("/api/cases");
  state.cases = payload.items;

  let activeFilter = "All";
  let activeId = state.cases[0]?.slug;
  const segments = ["All", ...new Set(state.cases.map((item) => item.segment))];

  const updateDetail = (item) => {
    detail.innerHTML = `
      <div class="detail-meta">
        <span class="section-kicker">${item.company}</span>
        <span class="tiny-pill">${item.fit}</span>
      </div>
      <h3>${item.title}</h3>
      <p>${item.summary}</p>
      <ul class="detail-list">
        ${item.actions.map((action) => `<li>${action}</li>`).join("")}
      </ul>
      <div class="case-metrics">
        ${item.result.map((metric) => {
          const parts = splitMetric(metric);
          return `<div><strong>${parts.primary}</strong><span>${parts.secondary}</span></div>`;
        }).join("")}
      </div>
    `;
  };

  const render = () => {
    const filtered = activeFilter === "All"
      ? state.cases
      : state.cases.filter((item) => item.segment === activeFilter);
    const current = filtered.find((item) => item.slug === activeId) || filtered[0];

    list.innerHTML = filtered.map((item) => `
      <article class="case-card reveal-up${item.slug === current.slug ? " active-card" : ""}" data-id="${item.slug}">
        <div class="case-head">
          <span class="section-kicker">${item.company}</span>
          <h3>${item.title}</h3>
        </div>
        <p>${item.summary}</p>
        <div class="case-metrics">
          ${item.result.map((metric) => {
            const parts = splitMetric(metric);
            return `<div><strong>${parts.primary}</strong><span>${parts.secondary}</span></div>`;
          }).join("")}
        </div>
      </article>
    `).join("");

    list.querySelectorAll(".case-card").forEach((card) => {
      card.addEventListener("click", () => {
        activeId = card.dataset.id;
        render();
      });
    });

    if (current) {
      updateDetail(current);
    }
  };

  const updateFilters = (value) => {
    activeFilter = value;
    activeId = state.cases[0]?.slug;
    renderPills(filters, segments, activeFilter, updateFilters);
    render();
  };

  renderPills(filters, segments, activeFilter, updateFilters);
  render();
};

const renderDashboard = async () => {
  const accountList = document.querySelector("#account-list");
  const taskList = document.querySelector("#task-list");
  const feedStream = document.querySelector("#feed-stream");
  const focusCard = document.querySelector("#focus-card");
  const healthFilters = document.querySelector("#health-filters");
  const simulateButton = document.querySelector("#simulate-feed");
  const status = document.querySelector("#prototype-status");
  const metricPipeline = document.querySelector("#metric-pipeline");
  const metricRisk = document.querySelector("#metric-risk");
  const metricPlaybook = document.querySelector("#metric-playbook");
  const metricExpansion = document.querySelector("#metric-expansion");

  if (!accountList || !taskList || !feedStream || !focusCard || !healthFilters) {
    return;
  }

  const session = await loadSession();
  if (!session) {
    window.location.href = "login.html";
    return;
  }

  const loadDashboard = async () => {
    state.dashboard = await apiFetch("/api/dashboard");

    if (status) {
      status.textContent = session.email;
    }

    if (metricPipeline) {
      metricPipeline.textContent = state.dashboard.metrics.pipeline_coverage;
    }

    if (metricRisk) {
      metricRisk.textContent = String(state.dashboard.metrics.renewal_risk);
    }

    if (metricPlaybook) {
      metricPlaybook.textContent = String(state.dashboard.metrics.playbooks_fired);
    }

    if (metricExpansion) {
      metricExpansion.textContent = state.dashboard.metrics.expansion_forecast;
    }
  };

  await loadDashboard();
  let activeHealth = "all";

  const renderAccounts = () => {
    const accounts = activeHealth === "all"
      ? state.dashboard.accounts
      : state.dashboard.accounts.filter((item) => item.health === activeHealth);

    accountList.innerHTML = accounts.map((item) => `
      <button class="table-row" type="button" data-name="${item.name}">
        <div>
          <strong>${item.name}</strong>
          <p>负责人 ${item.owner}</p>
        </div>
        <div>
          <strong>${item.stage}</strong>
          <p>客户阶段</p>
        </div>
        <div>
          <strong>${item.score}</strong>
          <p>健康分</p>
        </div>
        <div>
          <span class="status-pill ${item.health}">${item.health_label}</span>
        </div>
      </button>
    `).join("");

    accountList.querySelectorAll(".table-row").forEach((row) => {
      row.addEventListener("click", () => {
        const account = state.dashboard.accounts.find((item) => item.name === row.dataset.name);
        if (!account) {
          return;
        }

        focusCard.innerHTML = `
          <span class="section-kicker">Focused Account</span>
          <h3>${account.name}</h3>
          <p>${account.owner} 正在负责该账户，当前阶段为 ${account.stage}，健康分 ${account.score}。</p>
          <ul class="focus-points">
            <li>建议检查最近 14 天关键功能使用趋势</li>
            <li>确认是否需要 AE 与 CSM 联合跟进</li>
            <li>将结果同步到本周经营驾驶舱备注</li>
          </ul>
        `;
      });
    });
  };

  const renderTasks = () => {
    taskList.innerHTML = state.dashboard.tasks.map((task) => `
      <article class="task-item" data-id="${task.id}">
        <div class="task-top">
          <strong>${task.title}</strong>
          <span class="status-pill ${task.status === "done" ? "good" : "watch"}">${task.priority}</span>
        </div>
        <p>${task.desc}</p>
        <div class="task-top">
          <span>${task.owner}</span>
          <div class="task-actions">
            <button type="button" data-action="done">标记完成</button>
            <button type="button" data-action="follow">加入周会</button>
          </div>
        </div>
      </article>
    `).join("");

    taskList.querySelectorAll(".task-actions button").forEach((button) => {
      button.addEventListener("click", async () => {
        const card = button.closest(".task-item");
        const taskId = Number(card.dataset.id);
        const action = button.dataset.action;

        try {
          if (action === "done") {
            await apiFetch(`/api/dashboard/tasks/${taskId}/complete`, { method: "POST" });
            showToast("任务已标记完成");
          } else {
            await apiFetch(`/api/dashboard/tasks/${taskId}/follow-up`, { method: "POST" });
            showToast("任务已加入周会列表");
          }

          await loadDashboard();
          renderTasks();
          renderFeed();
          renderAccounts();
        } catch (error) {
          showToast(error.message || "操作失败");
        }
      });
    });
  };

  const renderFeed = () => {
    feedStream.innerHTML = state.dashboard.feed.map((item) => `
      <article class="feed-item">
        <div class="feed-top">
          <strong>${item.title}</strong>
          <span class="tiny-pill">${item.time}</span>
        </div>
        <p>${item.text}</p>
      </article>
    `).join("");
  };

  const renderFocus = () => {
    focusCard.innerHTML = `
      <span class="section-kicker">Management Focus</span>
      <h3>${state.dashboard.focus.title}</h3>
      <p>${state.dashboard.focus.text}</p>
      <ul class="focus-points">
        ${state.dashboard.focus.points.map((item) => `<li>${item}</li>`).join("")}
      </ul>
    `;
  };

  const filters = ["all", "good", "watch", "risk"];
  const labels = { all: "全部", good: "稳定", watch: "关注", risk: "风险" };
  const updateFilterPills = () => {
    healthFilters.innerHTML = filters.map((item) => `
      <button class="filter-pill${item === activeHealth ? " active" : ""}" type="button" data-health="${item}">${labels[item]}</button>
    `).join("");

    healthFilters.querySelectorAll("button").forEach((button) => {
      button.addEventListener("click", () => {
        activeHealth = button.dataset.health;
        updateFilterPills();
        renderAccounts();
      });
    });
  };

  if (simulateButton) {
    simulateButton.addEventListener("click", async () => {
      try {
        await apiFetch("/api/dashboard/feed/simulate", { method: "POST" });
        await loadDashboard();
        renderFeed();
        showToast("已生成一条新的模拟动态");
      } catch (error) {
        showToast(error.message || "生成失败");
      }
    });
  }

  updateFilterPills();
  renderFocus();
  renderAccounts();
  renderTasks();
  renderFeed();
};

const init = async () => {
  setupCounters();
  setupForms();

  try {
    await Promise.allSettled([
      renderBlogPrototype(),
      renderCasePrototype(),
      renderDashboard()
    ]);
  } catch {
    showToast("页面初始化失败");
  }
};

init();
