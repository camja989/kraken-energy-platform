from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from django.utils import timezone

from billing.models import Bill
from meters.models import Meter, MeterReading
from tariffs.models import Agreement


@login_required
def index(request):
    """Main dashboard: usage overview and recent bills."""
    try:
        profile = request.user.profile
    except AttributeError:
        return render(request, 'dashboard/index.html', {})

    meters = Meter.objects.filter(customer=profile, is_active=True)
    recent_bills = Bill.objects.filter(customer=profile).order_by('-period_end')[:5]
    recent_readings = (
        MeterReading.objects
        .filter(meter__customer=profile, status=MeterReading.STATUS_VALIDATED)
        .order_by('-read_at')[:10]
    )

    # Build monthly usage data for Chart.js (last 6 months)
    from django.db.models import Sum
    from django.db.models.functions import TruncMonth

    monthly_usage = list(
        MeterReading.objects
        .filter(meter__customer=profile, status=MeterReading.STATUS_VALIDATED)
        .annotate(month=TruncMonth('read_at'))
        .values('month', 'meter__fuel_type')
        .annotate(total=Sum('reading_value'))
        .order_by('month')
    )

    context = {
        'meters': meters,
        'recent_bills': recent_bills,
        'recent_readings': recent_readings,
        'monthly_usage': monthly_usage,
        'outstanding_amount': recent_bills.filter(
            status__in=[Bill.STATUS_ISSUED, Bill.STATUS_OVERDUE]
        ).aggregate(total=Sum('total_amount'))['total'] or 0,
    }
    return render(request, 'dashboard/index.html', context)


@login_required
def submit_reading(request):
    """Form to submit a new meter reading."""
    from django import forms

    class ReadingForm(forms.Form):
        meter = forms.ModelChoiceField(
            queryset=Meter.objects.filter(customer=request.user.profile, is_active=True)
        )
        reading_value = forms.DecimalField(max_digits=10, decimal_places=3)
        read_at = forms.DateTimeField(
            initial=timezone.now,
            widget=forms.DateTimeInput(attrs={'type': 'datetime-local'}),
        )

    if request.method == 'POST':
        form = ReadingForm(request.POST)
        if form.is_valid():
            MeterReading.objects.create(
                meter=form.cleaned_data['meter'],
                reading_value=form.cleaned_data['reading_value'],
                read_at=form.cleaned_data['read_at'],
                source=MeterReading.SOURCE_CUSTOMER,
            )
            from django.contrib import messages
            messages.success(request, "Reading submitted! Validation is in progress.")
            from django.shortcuts import redirect
            return redirect('dashboard:index')
    else:
        form = ReadingForm()

    return render(request, 'dashboard/submit_reading.html', {'form': form})


@login_required
def bills(request):
    """Complete bill history."""
    from django.db.models import Sum
    profile = request.user.profile
    bill_list = Bill.objects.filter(customer=profile).order_by('-period_end')
    total_paid = bill_list.filter(status=Bill.STATUS_PAID).aggregate(
        total=Sum('total_amount')
    )['total'] or 0
    return render(request, 'dashboard/bills.html', {
        'bills': bill_list,
        'total_paid': total_paid,
    })


@login_required
def tariffs_view(request):
    """Compare available tariffs."""
    from tariffs.models import Tariff
    profile = request.user.profile
    all_tariffs = Tariff.objects.filter(is_active=True)
    my_agreements = Agreement.objects.filter(meter__customer=profile).select_related('tariff', 'meter')
    return render(request, 'dashboard/tariffs.html', {
        'tariffs': all_tariffs,
        'agreements': my_agreements,
    })
