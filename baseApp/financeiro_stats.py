"""Motor de estatísticas financeiras, DRE gerencial e gráficos SVG do MedFlow."""

from calendar import monthrange
from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal
import math

from django.db.models import Avg, Count, Max, Min, Q, Sum
from django.utils import timezone

from .models import LancamentoFinanceiro


ZERO = Decimal('0.00')

MESES_PT = [
    '',
    'Jan',
    'Fev',
    'Mar',
    'Abr',
    'Mai',
    'Jun',
    'Jul',
    'Ago',
    'Set',
    'Out',
    'Nov',
    'Dez',
]

CORES_FORMA = {
    'PIX': '#0f766e',
    'CARTAO_CREDITO': '#2563eb',
    'CARTAO_DEBITO': '#7c3aed',
    'DINHEIRO': '#16a34a',
    'CONVENIO': '#d97706',
    'TRANSFERENCIA': '#475569',
}

BADGE_FORMA = {
    'PIX': 'teal',
    'CARTAO_CREDITO': 'blue',
    'CARTAO_DEBITO': 'purple',
    'DINHEIRO': 'green',
    'CONVENIO': 'amber',
    'TRANSFERENCIA': 'slate',
}

PERIODO_LABELS = {
    'todos': 'Todo o período',
    'mes_atual': 'Mês atual',
    '30dias': 'Últimos 30 dias',
    'trimestre': 'Últimos 90 dias',
    'ano': 'Este ano',
    'personalizado': 'Período personalizado',
}


def formatar_brl(valor) -> str:
    """Formata um Decimal/float como moeda brasileira (ex: R$ 1.250,00)."""
    if valor is None:
        valor = ZERO
    val = Decimal(valor).quantize(Decimal('0.01'))
    negativo = val < 0
    val_abs = abs(val)
    inteiro, frac = f'{val_abs:.2f}'.split('.')
    partes = []
    while len(inteiro) > 3:
        partes.append(inteiro[-3:])
        inteiro = inteiro[:-3]
    partes.append(inteiro)
    inteiro_fmt = '.'.join(reversed(partes))
    sinal = '-' if negativo else ''
    return f'{sinal}R$ {inteiro_fmt},{frac}'


def formatar_brl_compacto(valor) -> str:
    """Formata valores monetários compactos para eixos de gráficos."""
    val = float(valor or 0)
    sinal = '-' if val < 0 else ''
    aval = abs(val)
    if aval >= 1_000_000:
        num = f'{aval / 1_000_000:.1f}'.replace('.', ',').rstrip('0').rstrip(',')
        return f'{sinal}R$ {num}M'
    if aval >= 1_000:
        num = f'{aval / 1_000:.1f}'.replace('.', ',').rstrip('0').rstrip(',')
        return f'{sinal}R$ {num}k'
    return f'{sinal}R$ {int(round(aval))}'


def _parse_date(valor: str):
    if not valor:
        return None
    try:
        return date.fromisoformat(valor.strip())
    except ValueError:
        return None


def _shift_month(year: int, month: int, delta: int):
    idx = (year * 12 + (month - 1)) + delta
    return idx // 12, (idx % 12) + 1


def _month_bounds(year: int, month: int):
    last_day = monthrange(year, month)[1]
    return date(year, month, 1), date(year, month, last_day)


def _nice_step(span: float, target_ticks: int = 4) -> float:
    if span <= 0:
        return 100.0
    raw = span / max(target_ticks, 1)
    mag = 10 ** math.floor(math.log10(raw))
    norm = raw / mag
    if norm <= 1:
        step = 1 * mag
    elif norm <= 2:
        step = 2 * mag
    elif norm <= 2.5:
        step = 2.5 * mag
    elif norm <= 5:
        step = 5 * mag
    else:
        step = 10 * mag
    return float(step)


def resolver_periodo(periodo: str, data_inicio_str: str, data_fim_str: str, hoje: date):
    """Resolve janela de datas ativa e janela anterior equivalente para comparação."""
    d_ini = _parse_date(data_inicio_str)
    d_fim = _parse_date(data_fim_str)

    if d_ini or d_fim:
        if d_ini and d_fim and d_ini > d_fim:
            d_ini, d_fim = d_fim, d_ini
        periodo = 'personalizado'
        prev_ini = prev_fim = None
        comp_label = ''
        if d_ini and d_fim:
            dias = (d_fim - d_ini).days + 1
            prev_fim = d_ini - timedelta(days=1)
            prev_ini = prev_fim - timedelta(days=dias - 1)
            comp_label = 'vs período anterior'
        return {
            'periodo': periodo,
            'periodo_label': PERIODO_LABELS['personalizado'],
            'data_inicio': d_ini,
            'data_fim': d_fim,
            'prev_inicio': prev_ini,
            'prev_fim': prev_fim,
            'comp_label': comp_label,
            'comp_mode': 'range',
        }

    if periodo not in PERIODO_LABELS or periodo == 'personalizado':
        periodo = 'todos'

    if periodo == 'mes_atual':
        d_ini, d_fim = _month_bounds(hoje.year, hoje.month)
        py, pm = _shift_month(hoje.year, hoje.month, -1)
        prev_ini, prev_fim = _month_bounds(py, pm)
        return {
            'periodo': periodo,
            'periodo_label': f'{MESES_PT[hoje.month]}/{hoje.year}',
            'data_inicio': d_ini,
            'data_fim': d_fim,
            'prev_inicio': prev_ini,
            'prev_fim': prev_fim,
            'comp_label': f'vs {MESES_PT[pm]}/{str(py)[-2:]}',
            'comp_mode': 'range',
        }

    if periodo == '30dias':
        d_ini = hoje - timedelta(days=29)
        d_fim = hoje
        prev_fim = d_ini - timedelta(days=1)
        prev_ini = prev_fim - timedelta(days=29)
        return {
            'periodo': periodo,
            'periodo_label': PERIODO_LABELS[periodo],
            'data_inicio': d_ini,
            'data_fim': d_fim,
            'prev_inicio': prev_ini,
            'prev_fim': prev_fim,
            'comp_label': 'vs 30d anteriores',
            'comp_mode': 'range',
        }

    if periodo == 'trimestre':
        d_ini = hoje - timedelta(days=89)
        d_fim = hoje
        prev_fim = d_ini - timedelta(days=1)
        prev_ini = prev_fim - timedelta(days=89)
        return {
            'periodo': periodo,
            'periodo_label': PERIODO_LABELS[periodo],
            'data_inicio': d_ini,
            'data_fim': d_fim,
            'prev_inicio': prev_ini,
            'prev_fim': prev_fim,
            'comp_label': 'vs 90d anteriores',
            'comp_mode': 'range',
        }

    if periodo == 'ano':
        d_ini = date(hoje.year, 1, 1)
        d_fim = date(hoje.year, 12, 31)
        prev_ini = date(hoje.year - 1, 1, 1)
        prev_fim = date(hoje.year - 1, 12, 31)
        return {
            'periodo': periodo,
            'periodo_label': f'Ano {hoje.year}',
            'data_inicio': d_ini,
            'data_fim': d_fim,
            'prev_inicio': prev_ini,
            'prev_fim': prev_fim,
            'comp_label': f'vs {hoje.year - 1}',
            'comp_mode': 'range',
        }

    # periodo == 'todos': compara mês atual com mês anterior (ou último mês ativo vs anterior)
    cur_ini, cur_fim = _month_bounds(hoje.year, hoje.month)
    py, pm = _shift_month(hoje.year, hoje.month, -1)
    prev_ini, prev_fim = _month_bounds(py, pm)
    return {
        'periodo': 'todos',
        'periodo_label': PERIODO_LABELS['todos'],
        'data_inicio': None,
        'data_fim': None,
        'comp_cur_inicio': cur_ini,
        'comp_cur_fim': cur_fim,
        'prev_inicio': prev_ini,
        'prev_fim': prev_fim,
        'comp_label': f'{MESES_PT[hoje.month]} vs {MESES_PT[pm]}',
        'comp_mode': 'mom',
    }


def _calcular_delta(atual: Decimal, anterior: Decimal, inverso: bool = False, comp_label: str = ''):
    """Calcula variação percentual entre dois períodos com semântica de cor."""
    if anterior == 0 and atual == 0:
        return {
            'tem_dado': False,
            'pct': Decimal('0.0'),
            'texto': '',
            'classe': 'neutral',
            'seta': '',
        }
    if anterior == 0:
        classe = 'bad' if inverso else 'good'
        return {
            'tem_dado': True,
            'pct': None,
            'texto': f'Novo ({comp_label})' if comp_label else 'Novo',
            'classe': classe,
            'seta': '▲',
        }

    pct = ((atual - anterior) / abs(anterior) * Decimal('100')).quantize(Decimal('0.1'))
    if pct > 0:
        classe = 'bad' if inverso else 'good'
        seta = '▲'
        sinal = '+'
    elif pct < 0:
        classe = 'good' if inverso else 'bad'
        seta = '▼'
        sinal = ''
    else:
        classe = 'neutral'
        seta = '•'
        sinal = ''

    pct_fmt = f'{sinal}{pct}'.replace('.', ',')
    sufixo = f' {comp_label}' if comp_label else ''
    return {
        'tem_dado': True,
        'pct': pct,
        'texto': f'{pct_fmt}%{sufixo}',
        'classe': classe,
        'seta': seta,
    }


def _somar_periodo(qs, d_ini, d_fim):
    sub = qs
    if d_ini:
        sub = sub.filter(data_vencimento__gte=d_ini)
    if d_fim:
        sub = sub.filter(data_vencimento__lte=d_fim)
    agg = sub.aggregate(
        rec_pagas=Sum('valor', filter=Q(tipo='RECEITA', status='PAGO')),
        desp_pagas=Sum('valor', filter=Q(tipo='DESPESA', status='PAGO')),
    )
    rec = agg['rec_pagas'] or ZERO
    desp = agg['desp_pagas'] or ZERO
    return rec, desp, rec - desp


def _construir_serie_mensal(base_qs, periodo_info: dict, hoje: date):
    """Monta série mensal de receitas, despesas e saldo + geometria do gráfico SVG."""
    d_ini = periodo_info['data_inicio']
    d_fim = periodo_info['data_fim']

    if d_ini and d_fim:
        start_ym = (d_ini.year, d_ini.month)
        end_ym = (d_fim.year, d_fim.month)
    else:
        extremos = base_qs.aggregate(min_d=Min('data_vencimento'), max_d=Max('data_vencimento'))
        min_d = extremos['min_d']
        max_d = extremos['max_d']
        if min_d and max_d:
            ref_end = max(max_d, hoje)
            end_ym = (ref_end.year, ref_end.month)
            min_ym = (min_d.year, min_d.month)
            # Garante ao menos 6 meses de contexto visual, limitado a 12 meses
            six_ago = _shift_month(end_ym[0], end_ym[1], -5)
            start_ym = min(min_ym, six_ago)
        else:
            end_ym = (hoje.year, hoje.month)
            start_ym = _shift_month(hoje.year, hoje.month, -5)

    # Gera lista cronológica de (ano, mês) limitada aos últimos 12 meses
    months = []
    cur_y, cur_m = start_ym
    while (cur_y, cur_m) <= end_ym:
        months.append((cur_y, cur_m))
        cur_y, cur_m = _shift_month(cur_y, cur_m, 1)
    if len(months) > 12:
        months = months[-12:]

    bucket = {
        ym: {
            'receitas': ZERO,
            'receitas_pendentes': ZERO,
            'despesas': ZERO,
            'despesas_pendentes': ZERO,
            'qtd': 0,
        }
        for ym in months
    }

    for row in base_qs.exclude(status='CANCELADO').values(
        'data_vencimento', 'tipo', 'status', 'valor'
    ):
        dv = row['data_vencimento']
        ym = (dv.year, dv.month)
        if ym not in bucket:
            continue
        b = bucket[ym]
        b['qtd'] += 1
        val = row['valor'] or ZERO
        if row['tipo'] == 'RECEITA':
            if row['status'] == 'PAGO':
                b['receitas'] += val
            elif row['status'] == 'PENDENTE':
                b['receitas_pendentes'] += val
        elif row['tipo'] == 'DESPESA':
            if row['status'] == 'PAGO':
                b['despesas'] += val
            elif row['status'] == 'PENDENTE':
                b['despesas_pendentes'] += val

    serie = []
    for y, m in months:
        b = bucket[(y, m)]
        rec = b['receitas']
        desp = b['despesas']
        saldo_m = rec - desp
        margem_m = (
            (saldo_m / rec * Decimal('100')).quantize(Decimal('0.1'))
            if rec > 0
            else (Decimal('-100.0') if desp > 0 else Decimal('0.0'))
        )
        serie.append(
            {
                'ano': y,
                'mes': m,
                'label': f'{MESES_PT[m]}/{str(y)[-2:]}',
                'label_longo': f'{MESES_PT[m]} de {y}',
                'receitas': rec,
                'receitas_pendentes': b['receitas_pendentes'],
                'despesas': desp,
                'despesas_pendentes': b['despesas_pendentes'],
                'saldo': saldo_m,
                'margem': margem_m,
                'qtd': b['qtd'],
                'receitas_fmt': formatar_brl(rec),
                'despesas_fmt': formatar_brl(desp),
                'saldo_fmt': formatar_brl(saldo_m),
                'pendentes_fmt': formatar_brl(b['receitas_pendentes']),
            }
        )

    # Estatísticas da série mensal
    meses_ativos = [m for m in serie if m['receitas'] > 0 or m['despesas'] > 0]
    if meses_ativos:
        receita_media_mensal = (
            sum((m['receitas'] for m in meses_ativos), ZERO) / Decimal(len(meses_ativos))
        ).quantize(Decimal('0.01'))
        despesa_media_mensal = (
            sum((m['despesas'] for m in meses_ativos), ZERO) / Decimal(len(meses_ativos))
        ).quantize(Decimal('0.01'))
        melhor_mes = max(meses_ativos, key=lambda m: (m['saldo'], m['receitas']))
        meses_positivos = sum(1 for m in meses_ativos if m['saldo'] >= 0)
    else:
        receita_media_mensal = ZERO
        despesa_media_mensal = ZERO
        melhor_mes = None
        meses_positivos = 0

    # Geometria SVG (viewBox 0 0 680 250)
    vb_w = 680.0
    vb_h = 250.0
    pad_l = 64.0
    pad_r = 18.0
    pad_t = 18.0
    pad_b = 36.0
    plot_w = vb_w - pad_l - pad_r
    plot_h = vb_h - pad_t - pad_b

    max_raw = max(
        [float(m['receitas']) for m in serie]
        + [float(m['despesas']) for m in serie]
        + [float(m['saldo']) for m in serie]
        + [0.0]
    )
    min_raw = min([float(m['saldo']) for m in serie] + [0.0])

    if max_raw == 0 and min_raw == 0:
        y_max = 400.0
        y_min = 0.0
        step = 100.0
    else:
        span = max(max_raw - min_raw, 100.0)
        step = _nice_step(span, target_ticks=4)
        y_max = math.ceil(max_raw / step) * step if max_raw > 0 else step
        y_min = math.floor(min_raw / step) * step if min_raw < 0 else 0.0
        if y_max == y_min:
            y_max = y_min + step

    def y_for(v: float) -> float:
        ratio = (v - y_min) / (y_max - y_min)
        return round(pad_t + plot_h * (1.0 - ratio), 2)

    y_zero = y_for(0.0)

    # Ticks do eixo Y
    y_ticks = []
    tick_val = y_min
    guard = 0
    while tick_val <= y_max + 1e-6 and guard < 12:
        y_ticks.append(
            {
                'y': f'{y_for(tick_val):.2f}',
                'label': formatar_brl_compacto(tick_val),
                'is_zero': abs(tick_val) < 1e-6,
            }
        )
        tick_val += step
        guard += 1

    n = max(len(serie), 1)
    slot_w = plot_w / n
    bar_w = min(22.0, max(8.0, slot_w * 0.27))
    bar_gap = 4.0

    pontos_svg = []
    line_coords = []
    for idx, m in enumerate(serie):
        cx = round(pad_l + (idx + 0.5) * slot_w, 2)
        rec_f = float(m['receitas'])
        desp_f = float(m['despesas'])
        saldo_f = float(m['saldo'])

        rec_y = y_for(rec_f)
        rec_h = round(max(0.0, y_zero - rec_y), 2)
        desp_y = y_for(desp_f)
        desp_h = round(max(0.0, y_zero - desp_y), 2)
        saldo_y = y_for(saldo_f)

        line_coords.append(f'{cx:.2f},{saldo_y:.2f}')
        pontos_svg.append(
            {
                **m,
                'cx': f'{cx:.2f}',
                'slot_x': f'{pad_l + idx * slot_w:.2f}',
                'slot_w': f'{slot_w:.2f}',
                'rec_x': f'{cx - bar_w - bar_gap / 2.0:.2f}',
                'rec_y': f'{rec_y:.2f}',
                'rec_h': f'{rec_h:.2f}',
                'desp_x': f'{cx + bar_gap / 2.0:.2f}',
                'desp_y': f'{desp_y:.2f}',
                'desp_h': f'{desp_h:.2f}',
                'bar_w': f'{bar_w:.2f}',
                'saldo_y': f'{saldo_y:.2f}',
                'saldo_positivo': saldo_f >= 0,
            }
        )

    chart = {
        'vb_w': int(vb_w),
        'vb_h': int(vb_h),
        'pad_l': f'{pad_l:.2f}',
        'pad_r': f'{pad_r:.2f}',
        'pad_t': f'{pad_t:.2f}',
        'pad_b': f'{pad_b:.2f}',
        'plot_w': f'{plot_w:.2f}',
        'plot_h': f'{plot_h:.2f}',
        'plot_right': f'{vb_w - pad_r:.2f}',
        'plot_bottom': f'{vb_h - pad_b:.2f}',
        'label_y': f'{vb_h - 12.0:.2f}',
        'y_zero': f'{y_zero:.2f}',
        'y_ticks': y_ticks,
        'pontos': pontos_svg,
        'saldo_polyline': ' '.join(line_coords),
        'tem_dados': any(m['receitas'] > 0 or m['despesas'] > 0 for m in serie),
        'receita_media_mensal': receita_media_mensal,
        'despesa_media_mensal': despesa_media_mensal,
        'melhor_mes': melhor_mes,
        'meses_ativos': len(meses_ativos),
        'meses_positivos': meses_positivos,
    }
    return serie, chart


def _construir_formas_pagamento(base_qs):
    """Composição de receitas por forma de pagamento + segmentos para gráfico donut SVG."""
    pagas_qs = base_qs.filter(tipo='RECEITA', status='PAGO')
    base_label = 'Receitas recebidas'
    if not pagas_qs.exists():
        pagas_qs = base_qs.filter(tipo='RECEITA', status__in=['PAGO', 'PENDENTE'])
        base_label = 'Receitas faturadas'

    labels_forma = dict(LancamentoFinanceiro.FORMA_CHOICES)
    rows = (
        pagas_qs.values('forma_pagamento')
        .annotate(total=Sum('valor'), qtd=Count('id'))
        .order_by('-total')
    )
    total_geral = sum((r['total'] or ZERO for r in rows), ZERO)

    raio = 64.0
    circ = 2.0 * math.pi * raio
    acumulado = 0.0
    itens = []

    for r in rows:
        cod = r['forma_pagamento']
        val = r['total'] or ZERO
        pct = (
            (val / total_geral * Decimal('100')).quantize(Decimal('0.1'))
            if total_geral > 0
            else Decimal('0.0')
        )
        frac = float(val / total_geral) if total_geral > 0 else 0.0
        seg_len = frac * circ
        # Pequeno respiro visual entre fatias quando há mais de uma forma
        vis_len = max(1.0, seg_len - (1.8 if len(rows) > 1 else 0.0)) if seg_len > 0 else 0.0
        itens.append(
            {
                'codigo': cod,
                'label': labels_forma.get(cod, cod),
                'total': val,
                'total_fmt': formatar_brl(val),
                'qtd': r['qtd'],
                'pct': pct,
                'pct_css': f'{float(pct):.1f}',
                'cor': CORES_FORMA.get(cod, '#0f766e'),
                'badge': BADGE_FORMA.get(cod, 'teal'),
                'dash_array': f'{vis_len:.2f} {max(0.0, circ - vis_len):.2f}',
                'dash_offset': f'{-acumulado:.2f}',
            }
        )
        acumulado += seg_len

    return {
        'base_label': base_label,
        'total': total_geral,
        'total_fmt': formatar_brl(total_geral),
        'itens': itens,
        'raio': f'{raio:.1f}',
        'circ': f'{circ:.2f}',
    }


def _construir_categorias(base_qs, tipo: str):
    """Agrupa receitas ou despesas ativas por categoria financeira."""
    labels_cat = dict(LancamentoFinanceiro.CATEGORIA_CHOICES)
    rows = (
        base_qs.filter(tipo=tipo)
        .exclude(status='CANCELADO')
        .values('categoria')
        .annotate(
            total=Sum('valor'),
            pago=Sum('valor', filter=Q(status='PAGO')),
            pendente=Sum('valor', filter=Q(status='PENDENTE')),
            qtd=Count('id'),
        )
        .order_by('-total')
    )
    total_geral = sum((r['total'] or ZERO for r in rows), ZERO)
    itens = []
    for r in rows:
        val = r['total'] or ZERO
        pct = (
            (val / total_geral * Decimal('100')).quantize(Decimal('0.1'))
            if total_geral > 0
            else Decimal('0.0')
        )
        itens.append(
            {
                'codigo': r['categoria'],
                'label': labels_cat.get(r['categoria'], r['categoria']),
                'total': val,
                'pago': r['pago'] or ZERO,
                'pendente': r['pendente'] or ZERO,
                'qtd': r['qtd'],
                'pct': pct,
                'pct_css': f'{float(pct):.1f}',
            }
        )
    return {'total': total_geral, 'itens': itens}


def _construir_faturamento_profissionais(base_qs):
    """Receitas ativas agrupadas por profissional da consulta vinculada (+ avulsas)."""
    ativas = (
        base_qs.filter(tipo='RECEITA')
        .exclude(status='CANCELADO')
        .select_related('agendamento__profissional', 'agendamento__profissional__perfil')
    )
    agrupado = defaultdict(
        lambda: {
            'nome': '',
            'especialidade': '',
            'qtd': 0,
            'recebido': ZERO,
            'pendente': ZERO,
            'total': ZERO,
            'is_avulso': False,
        }
    )

    total_geral = ZERO
    for lanc in ativas:
        val = lanc.valor or ZERO
        total_geral += val
        if lanc.agendamento_id and lanc.agendamento.profissional_id:
            prof = lanc.agendamento.profissional
            key = f'prof_{prof.pk}'
            item = agrupado[key]
            if not item['nome']:
                item['nome'] = prof.get_full_name() or prof.username
                perfil = getattr(prof, 'perfil', None)
                item['especialidade'] = (
                    (perfil.especialidade or perfil.get_cargo_display())
                    if perfil
                    else 'Especialista'
                )
        else:
            key = 'avulso'
            item = agrupado[key]
            if not item['nome']:
                item['nome'] = 'Receitas Avulsas / Diretas'
                item['especialidade'] = 'Sem consulta vinculada'
                item['is_avulso'] = True

        item['qtd'] += 1
        item['total'] += val
        if lanc.status == 'PAGO':
            item['recebido'] += val
        elif lanc.status == 'PENDENTE':
            item['pendente'] += val

    itens = sorted(
        agrupado.values(),
        key=lambda x: (x['is_avulso'], -x['total']),
    )
    for item in itens:
        item['ticket_medio'] = (
            (item['total'] / Decimal(item['qtd'])).quantize(Decimal('0.01'))
            if item['qtd'] > 0
            else ZERO
        )
        pct = (
            (item['total'] / total_geral * Decimal('100')).quantize(Decimal('0.1'))
            if total_geral > 0
            else Decimal('0.0')
        )
        item['pct'] = pct
        item['pct_css'] = f'{float(pct):.1f}'

    return {'total': total_geral, 'itens': itens}


def _construir_convenios(base_qs):
    """Receitas ativas agrupadas por Particular vs Convênios."""
    ativas = (
        base_qs.filter(tipo='RECEITA')
        .exclude(status='CANCELADO')
        .select_related('paciente')
    )
    agrupado = defaultdict(
        lambda: {'nome': '', 'qtd': 0, 'recebido': ZERO, 'pendente': ZERO, 'total': ZERO}
    )
    total_geral = ZERO
    for lanc in ativas:
        val = lanc.valor or ZERO
        total_geral += val
        if lanc.paciente_id:
            nome = (lanc.paciente.convenio or '').strip() or 'Particular'
        elif lanc.forma_pagamento == 'CONVENIO' or lanc.categoria == 'CONVENIO_REPASSE':
            nome = 'Convênio (Repasse)'
        else:
            nome = 'Particular / Avulso'

        item = agrupado[nome]
        item['nome'] = nome
        item['qtd'] += 1
        item['total'] += val
        if lanc.status == 'PAGO':
            item['recebido'] += val
        elif lanc.status == 'PENDENTE':
            item['pendente'] += val

    itens = sorted(agrupado.values(), key=lambda x: -x['total'])
    for item in itens:
        pct = (
            (item['total'] / total_geral * Decimal('100')).quantize(Decimal('0.1'))
            if total_geral > 0
            else Decimal('0.0')
        )
        item['pct'] = pct
        item['pct_css'] = f'{float(pct):.1f}'
        item['is_particular'] = 'particular' in item['nome'].lower()
    return {'total': total_geral, 'itens': itens}


def _construir_aging_recebiveis(base_qs, hoje: date):
    """Faixas de vencimento (Aging) das contas a receber pendentes."""
    pendentes = base_qs.filter(tipo='RECEITA', status='PENDENTE').values('data_vencimento', 'valor')

    faixas = [
        {'codigo': 'atraso_30', 'label': 'Vencidas há +30 dias', 'badge': 'red', 'qtd': 0, 'valor': ZERO},
        {'codigo': 'atraso_1_30', 'label': 'Vencidas (1 a 30 dias)', 'badge': 'amber', 'qtd': 0, 'valor': ZERO},
        {'codigo': 'vence_7', 'label': 'Vencem em até 7 dias', 'badge': 'blue', 'qtd': 0, 'valor': ZERO},
        {'codigo': 'futuro', 'label': 'A vencer (+7 dias)', 'badge': 'teal', 'qtd': 0, 'valor': ZERO},
    ]

    total = ZERO
    for row in pendentes:
        val = row['valor'] or ZERO
        total += val
        delta = (row['data_vencimento'] - hoje).days
        if delta < -30:
            idx = 0
        elif delta < 0:
            idx = 1
        elif delta <= 7:
            idx = 2
        else:
            idx = 3
        faixas[idx]['qtd'] += 1
        faixas[idx]['valor'] += val

    for f in faixas:
        pct = (
            (f['valor'] / total * Decimal('100')).quantize(Decimal('0.1'))
            if total > 0
            else Decimal('0.0')
        )
        f['pct'] = pct
        f['pct_css'] = f'{float(pct):.1f}'

    return {'total': total, 'faixas': faixas}


def calcular_estatisticas_financeiras(
    periodo: str = 'todos',
    data_inicio_str: str = '',
    data_fim_str: str = '',
    hoje: date | None = None,
):
    """Calcula todo o painel analítico financeiro para o período selecionado."""
    hoje = hoje or timezone.localdate()
    periodo_info = resolver_periodo(periodo, data_inicio_str, data_fim_str, hoje)

    todos_qs = LancamentoFinanceiro.objects.all()
    base_qs = todos_qs
    if periodo_info['data_inicio']:
        base_qs = base_qs.filter(data_vencimento__gte=periodo_info['data_inicio'])
    if periodo_info['data_fim']:
        base_qs = base_qs.filter(data_vencimento__lte=periodo_info['data_fim'])

    # Agregações principais
    agg = base_qs.aggregate(
        receitas_pagas=Sum('valor', filter=Q(tipo='RECEITA', status='PAGO')),
        qtd_receitas_pagas=Count('id', filter=Q(tipo='RECEITA', status='PAGO')),
        receitas_pendentes=Sum('valor', filter=Q(tipo='RECEITA', status='PENDENTE')),
        qtd_receitas_pendentes=Count('id', filter=Q(tipo='RECEITA', status='PENDENTE')),
        receitas_canceladas=Sum('valor', filter=Q(tipo='RECEITA', status='CANCELADO')),
        qtd_receitas_canceladas=Count('id', filter=Q(tipo='RECEITA', status='CANCELADO')),
        despesas_pagas=Sum('valor', filter=Q(tipo='DESPESA', status='PAGO')),
        qtd_despesas_pagas=Count('id', filter=Q(tipo='DESPESA', status='PAGO')),
        despesas_pendentes=Sum('valor', filter=Q(tipo='DESPESA', status='PENDENTE')),
        qtd_despesas_pendentes=Count('id', filter=Q(tipo='DESPESA', status='PENDENTE')),
        despesas_canceladas=Sum('valor', filter=Q(tipo='DESPESA', status='CANCELADO')),
        qtd_despesas_canceladas=Count('id', filter=Q(tipo='DESPESA', status='CANCELADO')),
        receitas_atrasadas=Sum(
            'valor', filter=Q(tipo='RECEITA', status='PENDENTE', data_vencimento__lt=hoje)
        ),
        qtd_receitas_atrasadas=Count(
            'id', filter=Q(tipo='RECEITA', status='PENDENTE', data_vencimento__lt=hoje)
        ),
        despesas_atrasadas=Sum(
            'valor', filter=Q(tipo='DESPESA', status='PENDENTE', data_vencimento__lt=hoje)
        ),
        qtd_despesas_atrasadas=Count(
            'id', filter=Q(tipo='DESPESA', status='PENDENTE', data_vencimento__lt=hoje)
        ),
        ticket_medio=Avg('valor', filter=Q(tipo='RECEITA', status__in=['PAGO', 'PENDENTE'])),
        ticket_medio_pago=Avg('valor', filter=Q(tipo='RECEITA', status='PAGO')),
        maior_receita=Max('valor', filter=Q(tipo='RECEITA', status__in=['PAGO', 'PENDENTE'])),
        menor_receita=Min('valor', filter=Q(tipo='RECEITA', status__in=['PAGO', 'PENDENTE'])),
    )

    receitas_pagas = agg['receitas_pagas'] or ZERO
    receitas_pendentes = agg['receitas_pendentes'] or ZERO
    receitas_canceladas = agg['receitas_canceladas'] or ZERO
    despesas_pagas = agg['despesas_pagas'] or ZERO
    despesas_pendentes = agg['despesas_pendentes'] or ZERO
    despesas_canceladas = agg['despesas_canceladas'] or ZERO
    receitas_atrasadas = agg['receitas_atrasadas'] or ZERO
    despesas_atrasadas = agg['despesas_atrasadas'] or ZERO

    qtd_receitas_pagas = agg['qtd_receitas_pagas'] or 0
    qtd_receitas_pendentes = agg['qtd_receitas_pendentes'] or 0
    qtd_receitas_canceladas = agg['qtd_receitas_canceladas'] or 0
    qtd_despesas_pagas = agg['qtd_despesas_pagas'] or 0
    qtd_despesas_pendentes = agg['qtd_despesas_pendentes'] or 0
    qtd_receitas_atrasadas = agg['qtd_receitas_atrasadas'] or 0
    qtd_despesas_atrasadas = agg['qtd_despesas_atrasadas'] or 0

    receita_liquida_faturada = receitas_pagas + receitas_pendentes
    receita_bruta_faturada = receita_liquida_faturada + receitas_canceladas
    saldo = receitas_pagas - despesas_pagas
    saldo_projetado = saldo + receitas_pendentes - despesas_pendentes

    if receitas_pagas > 0:
        margem_liquida = (saldo / receitas_pagas * Decimal('100')).quantize(Decimal('0.1'))
        indice_despesas = (despesas_pagas / receitas_pagas * Decimal('100')).quantize(Decimal('0.1'))
    elif despesas_pagas > 0:
        margem_liquida = Decimal('-100.0')
        indice_despesas = Decimal('100.0')
    else:
        margem_liquida = Decimal('0.0')
        indice_despesas = Decimal('0.0')

    razao_cobertura = (
        (receitas_pagas / despesas_pagas).quantize(Decimal('0.1'))
        if despesas_pagas > 0
        else None
    )

    taxa_recebimento = (
        (receitas_pagas / receita_liquida_faturada * Decimal('100')).quantize(Decimal('0.1'))
        if receita_liquida_faturada > 0
        else Decimal('0.0')
    )
    taxa_inadimplencia = (
        (receitas_atrasadas / receita_liquida_faturada * Decimal('100')).quantize(Decimal('0.1'))
        if receita_liquida_faturada > 0
        else Decimal('0.0')
    )
    taxa_cancelamento = (
        (receitas_canceladas / receita_bruta_faturada * Decimal('100')).quantize(Decimal('0.1'))
        if receita_bruta_faturada > 0
        else Decimal('0.0')
    )

    ticket_medio = (
        Decimal(agg['ticket_medio']).quantize(Decimal('0.01'))
        if agg['ticket_medio'] is not None
        else ZERO
    )
    ticket_medio_pago = (
        Decimal(agg['ticket_medio_pago']).quantize(Decimal('0.01'))
        if agg['ticket_medio_pago'] is not None
        else ZERO
    )

    # Média de dias em atraso (receitas vencidas)
    atrasos_dias = [
        (hoje - d).days
        for d in base_qs.filter(
            tipo='RECEITA', status='PENDENTE', data_vencimento__lt=hoje
        ).values_list('data_vencimento', flat=True)
    ]
    media_dias_atraso = round(sum(atrasos_dias) / len(atrasos_dias)) if atrasos_dias else 0

    # Prazo Médio de Recebimento (PMR em dias relativos ao vencimento)
    prazos = [
        (dp - dv).days
        for dv, dp in base_qs.filter(
            tipo='RECEITA', status='PAGO', data_pagamento__isnull=False
        ).values_list('data_vencimento', 'data_pagamento')
    ]
    if prazos:
        pmr_dias = round(sum(prazos) / len(prazos), 1)
        if pmr_dias == 0:
            pmr_label = 'No vencimento (0d)'
        elif pmr_dias < 0:
            pmr_num = f'{abs(pmr_dias):.1f}'.replace('.', ',')
            pmr_label = f'{pmr_num}d antecipado'
        else:
            pmr_num = f'{pmr_dias:.1f}'.replace('.', ',')
            pmr_label = f'+{pmr_num}d após venc.'
    else:
        pmr_dias = None
        pmr_label = '—'

    # Comparativo com período anterior (MoM ou PoP)
    if periodo_info['comp_mode'] == 'mom':
        cur_rec, cur_desp, cur_saldo = _somar_periodo(
            todos_qs, periodo_info['comp_cur_inicio'], periodo_info['comp_cur_fim']
        )
        prev_rec, prev_desp, prev_saldo = _somar_periodo(
            todos_qs, periodo_info['prev_inicio'], periodo_info['prev_fim']
        )
        # Se o mês atual ainda não tem lançamentos, compara o último mês com lançamentos vs anterior
        if cur_rec == 0 and cur_desp == 0:
            ultimo = todos_qs.exclude(status='CANCELADO').aggregate(max_d=Max('data_vencimento'))['max_d']
            if ultimo:
                u_ini, u_fim = _month_bounds(ultimo.year, ultimo.month)
                py, pm = _shift_month(ultimo.year, ultimo.month, -1)
                p_ini, p_fim = _month_bounds(py, pm)
                cur_rec, cur_desp, cur_saldo = _somar_periodo(todos_qs, u_ini, u_fim)
                prev_rec, prev_desp, prev_saldo = _somar_periodo(todos_qs, p_ini, p_fim)
                periodo_info['comp_label'] = f'{MESES_PT[ultimo.month]} vs {MESES_PT[pm]}'
    elif periodo_info.get('prev_inicio') and periodo_info.get('prev_fim'):
        cur_rec, cur_desp, cur_saldo = receitas_pagas, despesas_pagas, saldo
        prev_rec, prev_desp, prev_saldo = _somar_periodo(
            todos_qs, periodo_info['prev_inicio'], periodo_info['prev_fim']
        )
    else:
        cur_rec = cur_desp = cur_saldo = prev_rec = prev_desp = prev_saldo = ZERO

    comp_label = periodo_info.get('comp_label', '')
    delta_receitas = _calcular_delta(cur_rec, prev_rec, inverso=False, comp_label=comp_label)
    delta_despesas = _calcular_delta(cur_desp, prev_desp, inverso=True, comp_label=comp_label)
    delta_saldo = _calcular_delta(cur_saldo, prev_saldo, inverso=False, comp_label=comp_label)

    # Gráficos e segmentações
    serie_mensal, chart_mensal = _construir_serie_mensal(base_qs, periodo_info, hoje)
    formas_pagamento = _construir_formas_pagamento(base_qs)
    categorias_receita = _construir_categorias(base_qs, 'RECEITA')
    categorias_despesa = _construir_categorias(base_qs, 'DESPESA')
    faturamento_profissionais = _construir_faturamento_profissionais(base_qs)
    faturamento_convenios = _construir_convenios(base_qs)
    aging_recebiveis = _construir_aging_recebiveis(base_qs, hoje)

    return {
        'base_qs': base_qs,
        'hoje': hoje,
        'periodo_info': periodo_info,
        'receitas_pagas': receitas_pagas,
        'qtd_receitas_pagas': qtd_receitas_pagas,
        'receitas_pendentes': receitas_pendentes,
        'qtd_receitas_pendentes': qtd_receitas_pendentes,
        'receitas_canceladas': receitas_canceladas,
        'qtd_receitas_canceladas': qtd_receitas_canceladas,
        'despesas_pagas': despesas_pagas,
        'qtd_despesas_pagas': qtd_despesas_pagas,
        'despesas_pendentes': despesas_pendentes,
        'qtd_despesas_pendentes': qtd_despesas_pendentes,
        'despesas_canceladas': despesas_canceladas,
        'receita_bruta_faturada': receita_bruta_faturada,
        'receita_liquida_faturada': receita_liquida_faturada,
        'saldo': saldo,
        'saldo_fmt': formatar_brl(saldo),
        'saldo_icon_cls': 'red' if saldo < 0 else 'teal',
        'saldo_val_cls': 'is-pos' if saldo > 0 else ('is-neg' if saldo < 0 else ''),
        'saldo_dre_cls': 'pos' if saldo >= 0 else 'neg',
        'saldo_projetado': saldo_projetado,
        'saldo_projetado_fmt': formatar_brl(saldo_projetado),
        'saldo_projetado_val_cls': 'is-neg' if saldo_projetado < 0 else '',
        'saldo_projetado_dre_cls': 'pos' if saldo_projetado >= 0 else 'neg',
        'margem_liquida': margem_liquida,
        'margem_cor': 'green' if margem_liquida >= 25 else ('amber' if margem_liquida >= 0 else 'red'),
        'margem_text_cls': 'pos' if margem_liquida >= 25 else ('warn' if margem_liquida >= 0 else 'neg'),
        'indice_despesas': indice_despesas,
        'razao_cobertura': razao_cobertura,
        'ticket_medio': ticket_medio,
        'ticket_medio_pago': ticket_medio_pago,
        'maior_receita': agg['maior_receita'] or ZERO,
        'menor_receita': agg['menor_receita'] or ZERO,
        'qtd_receitas_ativas': qtd_receitas_pagas + qtd_receitas_pendentes,
        'taxa_recebimento': taxa_recebimento,
        'taxa_recebimento_css': f'{float(taxa_recebimento):.1f}',
        'taxa_recebimento_cor': (
            'green' if taxa_recebimento >= 80 else ('amber' if taxa_recebimento >= 50 else 'red')
        ),
        'receitas_atrasadas': receitas_atrasadas,
        'qtd_receitas_atrasadas': qtd_receitas_atrasadas,
        'inadimplencia_badge_cls': 'green' if qtd_receitas_atrasadas == 0 else 'red',
        'inadimplencia_val_cls': 'is-neg' if receitas_atrasadas > 0 else '',
        'despesas_atrasadas': despesas_atrasadas,
        'qtd_despesas_atrasadas': qtd_despesas_atrasadas,
        'total_atrasados_count': qtd_receitas_atrasadas + qtd_despesas_atrasadas,
        'total_atrasados_valor': receitas_atrasadas + despesas_atrasadas,
        'taxa_inadimplencia': taxa_inadimplencia,
        'media_dias_atraso': media_dias_atraso,
        'taxa_cancelamento': taxa_cancelamento,
        'pmr_dias': pmr_dias,
        'pmr_label': pmr_label,
        'delta_receitas': delta_receitas,
        'delta_despesas': delta_despesas,
        'delta_saldo': delta_saldo,
        'serie_mensal': serie_mensal,
        'chart_mensal': chart_mensal,
        'formas_pagamento': formas_pagamento,
        'categorias_receita': categorias_receita,
        'categorias_despesa': categorias_despesa,
        'faturamento_profissionais': faturamento_profissionais,
        'faturamento_convenios': faturamento_convenios,
        'aging_recebiveis': aging_recebiveis,
    }


def filtrar_lancamentos_financeiros(base_qs, params, hoje: date):
    """Aplica filtros de tabela (tipo, status/atrasado, categoria, forma, busca) e soma subtotais."""
    tipo = (params.get('tipo') or '').strip()
    status = (params.get('status') or '').strip()
    categoria = (params.get('categoria') or '').strip()
    forma = (params.get('forma') or '').strip()
    q = (params.get('q') or '').strip()

    qs = base_qs.select_related('paciente', 'agendamento', 'agendamento__profissional', 'registrado_por')

    if tipo in ('RECEITA', 'DESPESA'):
        qs = qs.filter(tipo=tipo)
    if status == 'ATRASADO':
        qs = qs.filter(status='PENDENTE', data_vencimento__lt=hoje)
    elif status in ('PAGO', 'PENDENTE', 'CANCELADO'):
        qs = qs.filter(status=status)
    if categoria:
        qs = qs.filter(categoria=categoria)
    if forma:
        qs = qs.filter(forma_pagamento=forma)
    if q:
        qs = qs.filter(
            Q(descricao__icontains=q)
            | Q(paciente__nome_completo__icontains=q)
            | Q(observacoes__icontains=q)
            | Q(agendamento__profissional__first_name__icontains=q)
            | Q(agendamento__profissional__last_name__icontains=q)
        )

    sub = qs.aggregate(
        total_rec=Sum('valor', filter=Q(tipo='RECEITA') & ~Q(status='CANCELADO')),
        total_desp=Sum('valor', filter=Q(tipo='DESPESA') & ~Q(status='CANCELADO')),
        qtd=Count('id'),
    )
    total_rec = sub['total_rec'] or ZERO
    total_desp = sub['total_desp'] or ZERO
    resumo_tabela = {
        'qtd': sub['qtd'] or 0,
        'receitas': total_rec,
        'despesas': total_desp,
        'liquido': total_rec - total_desp,
        'liquido_fmt': formatar_brl(total_rec - total_desp),
    }

    return qs, {
        'tipo': tipo,
        'status': status,
        'categoria': categoria,
        'forma': forma,
        'q': q,
        'tem_filtros': any([tipo, status, categoria, forma, q]),
        'resumo_tabela': resumo_tabela,
    }

