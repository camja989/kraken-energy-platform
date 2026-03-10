"""
One-time script to write all Django HTML templates.
Run from the project root: python3 write_templates.py
"""
import pathlib

BASE = pathlib.Path('/Users/jack/kraken_portfolio_project/kraken')


def write(path: str, content: str):
    p = BASE / path
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content)
    print(f"  wrote {path}")


# ── base.html ──────────────────────────────────────────────────────────────────
write('mysite/templates/mysite/base.html', """\
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{% block title %}Kraken Energy{% endblock %}</title>
  <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
  <link href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.css" rel="stylesheet">
  <style>
    body { background:#f8f9fa; }
    .sidebar { min-height:100vh; background:#4b2d83; }
    .sidebar .nav-link { color:rgba(255,255,255,.75); border-radius:.375rem; }
    .sidebar .nav-link:hover,.sidebar .nav-link.active { color:#fff; background:rgba(255,255,255,.12); }
    .sidebar .brand { color:#fff; font-weight:700; font-size:1.3rem; text-decoration:none; }
    .card { border:none; box-shadow:0 1px 4px rgba(0,0,0,.07); }
    .badge-tracker { background:#00b4b1 !important; }
  </style>
  {% block extra_head %}{% endblock %}
</head>
<body>
<div class="container-fluid">
 <div class="row g-0">
  <nav class="col-md-2 sidebar d-flex flex-column p-3">
    <a class="brand mb-4" href="{% url 'dashboard:index' %}">&#9889; Kraken Energy</a>
    <ul class="nav flex-column gap-1 flex-grow-1">
      <li class="nav-item">
        <a class="nav-link {% if request.resolver_match.url_name == 'index' %}active{% endif %}" href="{% url 'dashboard:index' %}">
          <i class="bi bi-speedometer2 me-2"></i>Dashboard</a>
      </li>
      <li class="nav-item">
        <a class="nav-link {% if request.resolver_match.url_name == 'submit_reading' %}active{% endif %}" href="{% url 'dashboard:submit_reading' %}">
          <i class="bi bi-pencil-square me-2"></i>Submit Reading</a>
      </li>
      <li class="nav-item">
        <a class="nav-link {% if request.resolver_match.url_name == 'bills' %}active{% endif %}" href="{% url 'dashboard:bills' %}">
          <i class="bi bi-receipt me-2"></i>Bills</a>
      </li>
      <li class="nav-item">
        <a class="nav-link {% if request.resolver_match.url_name == 'tariffs' %}active{% endif %}" href="{% url 'dashboard:tariffs' %}">
          <i class="bi bi-lightning-charge me-2"></i>Tariffs</a>
      </li>
      <li class="nav-item mt-3">
        <a class="nav-link" href="/api/docs/" target="_blank">
          <i class="bi bi-code-slash me-2"></i>API Docs</a>
      </li>
    </ul>
    {% if user.is_authenticated %}
    <div class="pt-3 border-top border-secondary">
      <small class="text-white-50">Signed in as</small><br>
      <span class="text-white">{{ user.get_full_name|default:user.username }}</span>
      <a href="{% url 'admin:index' %}" class="d-block text-white-50 small mt-1">Admin &#8599;</a>
    </div>
    {% endif %}
  </nav>
  <main class="col-md-10 p-4">
    {% if messages %}
      {% for message in messages %}
        <div class="alert alert-{{ message.tags|default:'info' }} alert-dismissible fade show">
          {{ message }}<button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        </div>
      {% endfor %}
    {% endif %}
    {% block content %}{% endblock %}
  </main>
 </div>
</div>
<script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/js/bootstrap.bundle.min.js"></script>
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.4/dist/chart.umd.min.js"></script>
{% block extra_scripts %}{% endblock %}
</body>
</html>
""")

# ── dashboard/index.html ───────────────────────────────────────────────────────
write('dashboard/templates/dashboard/index.html', """\
{% extends "mysite/base.html" %}
{% block title %}Dashboard — Kraken Energy{% endblock %}

{% block content %}
<div class="d-flex justify-content-between align-items-center mb-4">
  <h4 class="mb-0">Welcome back, {{ user.first_name|default:user.username }}</h4>
  <a href="{% url 'dashboard:submit_reading' %}" class="btn btn-primary btn-sm">
    <i class="bi bi-plus-circle me-1"></i>Submit Reading
  </a>
</div>

<!-- KPI cards -->
<div class="row g-3 mb-4">
  <div class="col-md-3">
    <div class="card p-3">
      <div class="text-muted small">Active Meters</div>
      <div class="fs-2 fw-bold">{{ meters.count }}</div>
    </div>
  </div>
  <div class="col-md-3">
    <div class="card p-3">
      <div class="text-muted small">Outstanding Balance</div>
      <div class="fs-2 fw-bold text-danger">${{ outstanding_amount|floatformat:2 }}</div>
    </div>
  </div>
  <div class="col-md-3">
    <div class="card p-3">
      <div class="text-muted small">Recent Readings</div>
      <div class="fs-2 fw-bold">{{ recent_readings.count }}</div>
    </div>
  </div>
  <div class="col-md-3">
    <div class="card p-3">
      <div class="text-muted small">Bills Issued</div>
      <div class="fs-2 fw-bold">{{ recent_bills.count }}</div>
    </div>
  </div>
</div>

<!-- Usage chart -->
<div class="card p-3 mb-4">
  <h6 class="mb-3">Monthly Energy Usage (kWh)</h6>
  <canvas id="usageChart" height="80"></canvas>
</div>

<!-- Recent readings table -->
<div class="card p-3 mb-4">
  <h6 class="mb-3">Recent Readings</h6>
  {% if recent_readings %}
  <div class="table-responsive">
    <table class="table table-sm table-hover align-middle mb-0">
      <thead class="table-light">
        <tr><th>Meter</th><th>Value (kWh)</th><th>Read at</th><th>Source</th><th>Status</th></tr>
      </thead>
      <tbody>
        {% for r in recent_readings %}
        <tr>
          <td><code>{{ r.meter.mpan_mprn }}</code></td>
          <td>{{ r.reading_value }}</td>
          <td>{{ r.read_at|date:"d M Y H:i" }}</td>
          <td>{{ r.get_source_display }}</td>
          <td>
            {% if r.status == 'VALIDATED' %}<span class="badge bg-success">Validated</span>
            {% elif r.status == 'PENDING' %}<span class="badge bg-warning text-dark">Pending</span>
            {% elif r.status == 'REJECTED' %}<span class="badge bg-danger">Rejected</span>
            {% else %}<span class="badge bg-secondary">{{ r.get_status_display }}</span>{% endif %}
          </td>
        </tr>
        {% endfor %}
      </tbody>
    </table>
  </div>
  {% else %}
    <p class="text-muted mb-0">No readings yet. <a href="{% url 'dashboard:submit_reading' %}">Submit your first reading.</a></p>
  {% endif %}
</div>

<!-- Recent bills -->
{% if recent_bills %}
<div class="card p-3">
  <h6 class="mb-3">Recent Bills</h6>
  <div class="table-responsive">
    <table class="table table-sm table-hover align-middle mb-0">
      <thead class="table-light">
        <tr><th>#</th><th>Period</th><th>Amount</th><th>Due</th><th>Status</th></tr>
      </thead>
      <tbody>
        {% for bill in recent_bills %}
        <tr>
          <td>#{{ bill.pk }}</td>
          <td>{{ bill.period_start|date:"d M" }} – {{ bill.period_end|date:"d M Y" }}</td>
          <td class="fw-semibold">{{ bill.currency }} {{ bill.total_amount }}</td>
          <td>{{ bill.due_date|date:"d M Y"|default:"–" }}</td>
          <td>
            {% if bill.status == 'PAID' %}<span class="badge bg-success">Paid</span>
            {% elif bill.status == 'OVERDUE' %}<span class="badge bg-danger">Overdue</span>
            {% elif bill.status == 'ISSUED' %}<span class="badge bg-primary">Issued</span>
            {% else %}<span class="badge bg-secondary">Pending</span>{% endif %}
          </td>
        </tr>
        {% endfor %}
      </tbody>
    </table>
  </div>
  <a href="{% url 'dashboard:bills' %}" class="btn btn-link btn-sm mt-2 p-0">View all bills &rarr;</a>
</div>
{% endif %}
{% endblock %}

{% block extra_scripts %}
<script>
(function () {
  const raw = {{ monthly_usage|default:"[]"|safe }};
  const labels = [...new Set(raw.map(d => d.month ? d.month.slice(0,7) : ''))].sort();
  const elec = labels.map(m => {
    const row = raw.find(d => d.month && d.month.startsWith(m) && d.meter__fuel_type === 'ELEC');
    return row ? parseFloat(row.total) : 0;
  });
  const gas = labels.map(m => {
    const row = raw.find(d => d.month && d.month.startsWith(m) && d.meter__fuel_type === 'GAS');
    return row ? parseFloat(row.total) : 0;
  });
  new Chart(document.getElementById('usageChart'), {
    type: 'bar',
    data: {
      labels,
      datasets: [
        { label: 'Electricity (kWh)', data: elec, backgroundColor: '#4b2d83' },
        { label: 'Gas (kWh)', data: gas, backgroundColor: '#00b4b1' },
      ]
    },
    options: { plugins: { legend: { position: 'bottom' } }, scales: { y: { beginAtZero: true } } }
  });
})();
</script>
{% endblock %}
""")

# ── dashboard/submit_reading.html ──────────────────────────────────────────────
write('dashboard/templates/dashboard/submit_reading.html', """\
{% extends "mysite/base.html" %}
{% block title %}Submit Reading — Kraken Energy{% endblock %}

{% block content %}
<div class="row justify-content-center">
  <div class="col-md-6">
    <h4 class="mb-4">Submit a Meter Reading</h4>
    <div class="card p-4">
      <form method="post">
        {% csrf_token %}
        {% for field in form %}
          <div class="mb-3">
            <label class="form-label fw-semibold" for="{{ field.id_for_label }}">{{ field.label }}</label>
            {{ field }}
            {% if field.errors %}
              <div class="text-danger small mt-1">{{ field.errors|join:", " }}</div>
            {% endif %}
            {% if field.help_text %}
              <div class="form-text">{{ field.help_text }}</div>
            {% endif %}
          </div>
        {% endfor %}
        <button type="submit" class="btn btn-primary w-100">
          <i class="bi bi-send me-2"></i>Submit Reading
        </button>
      </form>
    </div>
    <p class="text-muted small mt-3">
      Readings are validated asynchronously. You'll see the status update in your
      <a href="{% url 'dashboard:index' %}">dashboard</a> within seconds.
    </p>
  </div>
</div>
{% endblock %}

{% block extra_scripts %}
<script>
  // Apply Bootstrap classes to all form inputs dynamically
  document.querySelectorAll('input, select, textarea').forEach(el => {
    el.classList.add('form-control');
  });
</script>
{% endblock %}
""")

# ── dashboard/bills.html ───────────────────────────────────────────────────────
write('dashboard/templates/dashboard/bills.html', """\
{% extends "mysite/base.html" %}
{% block title %}Bills — Kraken Energy{% endblock %}

{% block content %}
<div class="d-flex justify-content-between align-items-center mb-4">
  <h4 class="mb-0">Your Bills</h4>
  <span class="text-muted small">Total paid: <strong>${{ total_paid|floatformat:2 }}</strong></span>
</div>
{% if bills %}
<div class="card">
  <div class="table-responsive">
    <table class="table table-hover align-middle mb-0">
      <thead class="table-light">
        <tr><th>#</th><th>Meter</th><th>Period</th><th>Amount</th><th>Due Date</th><th>Status</th></tr>
      </thead>
      <tbody>
        {% for bill in bills %}
        <tr>
          <td>#{{ bill.pk }}</td>
          <td><code>{{ bill.meter.mpan_mprn }}</code><br><small class="text-muted">{{ bill.meter.get_fuel_type_display }}</small></td>
          <td>{{ bill.period_start|date:"d M Y" }}<br><small class="text-muted">to {{ bill.period_end|date:"d M Y" }}</small></td>
          <td class="fw-semibold">{{ bill.currency }} {{ bill.total_amount }}</td>
          <td>{{ bill.due_date|date:"d M Y"|default:"–" }}</td>
          <td>
            {% if bill.status == 'PAID' %}<span class="badge bg-success">Paid</span>
            {% elif bill.status == 'OVERDUE' %}<span class="badge bg-danger">Overdue</span>
            {% elif bill.status == 'ISSUED' %}<span class="badge bg-primary">Issued</span>
            {% else %}<span class="badge bg-secondary">Pending</span>{% endif %}
          </td>
        </tr>
        {% endfor %}
      </tbody>
    </table>
  </div>
</div>
{% else %}
  <div class="alert alert-info">No bills yet. Bills are generated automatically at the end of each month.</div>
{% endif %}
{% endblock %}
""")

# ── dashboard/tariffs.html ─────────────────────────────────────────────────────
write('dashboard/templates/dashboard/tariffs.html', """\
{% extends "mysite/base.html" %}
{% block title %}Tariffs — Kraken Energy{% endblock %}

{% block content %}
<h4 class="mb-4">Energy Tariffs</h4>

{% if agreements %}
<h6 class="text-muted mb-3">Your current agreements</h6>
<div class="row g-3 mb-4">
  {% for agreement in agreements %}
  <div class="col-md-6">
    <div class="card p-3 border-start border-4 border-primary">
      <div class="fw-semibold">{{ agreement.tariff.name }}</div>
      <div class="text-muted small">{{ agreement.meter.get_fuel_type_display }} &mdash; {{ agreement.meter.mpan_mprn }}</div>
      <div class="mt-2 d-flex gap-3">
        <span><strong>{{ agreement.tariff.unit_rate }}</strong> c/kWh</span>
        <span><strong>{{ agreement.tariff.standing_charge }}</strong> c/day</span>
        <span class="badge {% if agreement.tariff.tariff_type == 'TRACKER' %}bg-info text-dark{% elif agreement.tariff.tariff_type == 'FIXED' %}bg-success{% else %}bg-secondary{% endif %}">
          {{ agreement.tariff.get_tariff_type_display }}</span>
      </div>
    </div>
  </div>
  {% endfor %}
</div>
{% endif %}

<h6 class="text-muted mb-3">All available tariffs</h6>
<div class="row g-3">
  {% for tariff in tariffs %}
  <div class="col-md-4">
    <div class="card p-3 h-100">
      <div class="d-flex justify-content-between align-items-start">
        <div class="fw-bold">{{ tariff.name }}</div>
        <span class="badge {% if tariff.tariff_type == 'TRACKER' %}bg-info text-dark{% elif tariff.tariff_type == 'FIXED' %}bg-success{% else %}bg-secondary{% endif %}">
          {{ tariff.get_tariff_type_display }}</span>
      </div>
      <div class="text-muted small mb-2">{{ tariff.get_fuel_type_display }}</div>
      <ul class="list-unstyled mb-0 small">
        <li><i class="bi bi-lightning-charge text-warning me-1"></i>Unit rate: <strong>{{ tariff.unit_rate }} c/kWh</strong></li>
        <li><i class="bi bi-calendar-day text-muted me-1"></i>Standing charge: <strong>{{ tariff.standing_charge }} c/day</strong></li>
        {% if tariff.valid_to %}<li class="text-muted">Valid until {{ tariff.valid_to }}</li>{% endif %}
      </ul>
      {% if tariff.tariff_type == 'TRACKER' %}
      <div class="alert alert-info mt-2 mb-0 py-1 px-2 small">
        <i class="bi bi-info-circle me-1"></i>
        Rates update every 30 minutes following wholesale market prices. Can go negative during high-renewable periods!
      </div>
      {% endif %}
    </div>
  </div>
  {% endfor %}
</div>
{% endblock %}
""")

print("All templates written successfully.")
