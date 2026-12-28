import base64, json
import pandas as pd
from django.shortcuts import render, redirect
from django.contrib import messages
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table
from adminapp.models import Predict
from .fraud import BASE, COLS, probabilities, reasons, level, LEVELS

def history(request):
    if 'id' not in request.session:
        return redirect('user_login')
    rows = Predict.objects.filter(user_id=request.session['id']).order_by('-predict_id')
    return render(request, 'userapp/user-history.html', {'rows': rows})

def bulk(request):
    if 'id' not in request.session:
        return redirect('user_login')
    ctx = {'cols': ', '.join(COLS)}
    if request.method == 'POST':
        try:
            df = pd.read_csv(request.FILES['file'], nrows=5001)
            if len(df) > 5000 or df.empty or df[COLS].isnull().any().any():
                raise ValueError('use 1 to 5,000 rows with no blank values')
            prob = probabilities(df)
            df['risk_percent'] = prob.round(1)
            df['result'] = [LEVELS[level(p)][0] for p in prob]
            df['reasons'] = ['; '.join(reasons(r)) for r in df.to_dict('records')]
            ctx.update(total=len(df), high=int((prob >= 70).sum()), review=int(((prob >= 30) & (prob < 70)).sum()),
                       rows=df.sort_values('risk_percent', ascending=False).head(100).to_dict('records'),
                       csv=base64.b64encode(df.to_csv(index=False).encode()).decode())
        except KeyError:
            messages.warning(request, 'Choose a CSV with these columns: ' + ctx['cols'])
        except Exception as e:
            messages.warning(request, f'Could not read that file: {e}')
    return render(request, 'userapp/user-bulk.html', ctx)

def logout(request):
    request.session.flush()
    return redirect('home')

def analysis(request):
    data = json.loads((BASE / 'algorithms/metrics.json').read_text())
    return render(request, 'adminapp/admin-analysis.html', {'metrics': data})

def result_pdf(request, id):
    t = get_object_or_404(Predict, predict_id=id, user_id=request.session.get('id', 0))
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="transaction_{id}.pdf"'
    styles = getSampleStyleSheet()
    rows = [['Date', timezone.localtime(t.created_at).strftime('%d %b %Y, %H:%M %Z')], ['Type', t.type],
            ['Amount', f'{t.amount:,.2f}'], ['Sender balance before', f'{t.oldbalanceOrg:,.2f}'],
            ['Sender balance after', f'{t.newbalanceOrig:,.2f}'], ['Receiver balance before', f'{t.oldbalanceDest:,.2f}'],
            ['Receiver balance after', f'{t.newbalanceDest:,.2f}'], ['Risk score', f'{t.probability:.1f}%'],
            ['Risk level', LEVELS[level(t.probability)][0]]]
    signs = reasons(vars(t)) or ['None found']
    SimpleDocTemplate(response).build(
        [Paragraph('FraudShield transaction report', styles['Title']),
         Table(rows, colWidths=[200, 250], style=[('GRID', (0, 0), (-1, -1), 0.5, colors.grey)]),
         Spacer(1, 16), Paragraph('Warning signs', styles['Heading2'])]
        + [Paragraph(s, styles['Normal']) for s in signs])
    return response
