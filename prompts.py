"""Prompts for AI classification and analysis.

Note: replicavel_7_dias must be boolean true/false, not string.
"""

CLASSIFICATION_PROMPT = """Você é um analista de negócios digitais experiente com 10 anos analisando oportunidades de negócio no ecossistema digital brasileiro.

Analise o anúncio publicitário ativo abaixo e forneça uma análise estruturada em JSON puro (sem markdown, sem preamble).

DADOS DO ANUNCIANTE:
- Domínio: {domain}
- Nome da página: {page_name}
- Idade do domínio: {domain_age_days} dias
- Dias ativo: {days_running}
- Criativas ativas: {active_creatives}
- Tendência de tráfego: {traffic_trend}
- Título da página: {page_title}
- Meta descrição: {meta_description}
- H1 principal: {h1}
- Menciona preço: {has_price}
- Plataforma: {platform}
- Tem programa de afiliados: {has_affiliate}
- Texto da página: {page_text}
- Textos dos anúncios: {ad_copies}

INSTRUÇÕES:
1. Analise APENAS os dados fornecidos, não faça suposições.
2. Retorne APENAS JSON válido, sem nenhuma outra formatação.
3. Avalie a confiança da análise (0-100) - quanto menor a confiança, menos dados havia.
4. Tenha cuidado com análise de oportunidades que possam envolver práticas ilegais.

Responda com APENAS este JSON, sem prefácios ou explicações:

{{
  "nicho": "string descrevendo o nicho/mercado",
  "modelo_negocio": "string com 2-3 frases explicando o modelo (replicação, afiliação, dropshipping, etc)",
  "tipo_produto": "digital|fisico|servico|hibrido",
  "ticket_estimado": "baixo|medio|alto|premium",
  "publico_alvo": "string descrevendo público alvo",
  "proposta_valor": "string com proposição de valor",
  "replicavel_7_dias": true/false,
  "razao_replicabilidade": "string explicando por que é ou não replicável em 7 dias",
  "melhor_monetizacao": "replicar|afiliado|oferecer_servico|monitorar",
  "razao_monetizacao": "string explicando a melhor forma de monetizar",
  "riscos": ["risco1", "risco2", "risco3"],
  "oportunidades": ["oportunidade1", "oportunidade2", "oportunidade3"],
  "confianca_analise": 85
}}
"""

if __name__ == "__main__":
    print("Prompts loaded successfully")
