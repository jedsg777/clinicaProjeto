from django.contrib import admin

from .models import (
    Agendamento,
    AnexoPaciente,
    AnexoUsuario,
    Doenca,
    Equipamento,
    LancamentoFinanceiro,
    Lembrete,
    LogAuditoria,
    Medicamento,
    Paciente,
    PerfilUsuario,
    RegistroProntuario,
    Sala,
    Tag,
)

admin.site.register(PerfilUsuario)
admin.site.register(Tag)
admin.site.register(Doenca)
admin.site.register(Medicamento)
admin.site.register(Paciente)
admin.site.register(Sala)
admin.site.register(Equipamento)
admin.site.register(Agendamento)
admin.site.register(RegistroProntuario)
admin.site.register(Lembrete)
admin.site.register(LancamentoFinanceiro)
admin.site.register(LogAuditoria)
admin.site.register(AnexoPaciente)
admin.site.register(AnexoUsuario)
