import os
from django.conf import settings
from django.core.management.base import BaseCommand
from accounts.models import User, Profile
from videos.models import Technology, Video
from courses.models import Course, Lesson, Challenge


class Command(BaseCommand):
    help = (
        "Enriquece todos os cursos cadastrados com conteúdo real, cronograma completo, "
        "pílulas de vídeo educativas reais, explicações teóricas e desafios práticos "
        "em todas as aulas para formação rápida com emissão garantida de certificado."
    )

    def handle(self, *args, **options):
        admin_user = (
            User.objects.filter(email='admin@codeview.com').first()
            or User.objects.filter(is_superuser=True).first()
            or User.objects.first()
        )

        # Configura avatar e perfil do mentor padrão (CodeView) para aparecer nos cards de curso
        if admin_user:
            profile, _ = Profile.objects.get_or_create(user=admin_user)
            if not profile.avatar:
                profile.avatar.name = 'avatars/codeview_mentor.png'
            if not profile.bio:
                profile.bio = 'Mentoria oficial de microaprendizado prático do CodeView.'
            if not profile.specialties:
                profile.specialties = 'Python, JavaScript, Django, Go, Arquitetura Web'
            profile.is_mentor = True
            profile.save()
            if not admin_user.first_name:
                admin_user.first_name = 'Mentor CodeView'
                admin_user.save(update_fields=['first_name'])

        # Garante que todas as tecnologias base existam no banco (mesmo sem rodar seed_videos)
        tech_py, _ = Technology.objects.get_or_create(slug='python', defaults={'name': 'Python', 'icon_name': 'PY', 'is_active': True})
        tech_js, _ = Technology.objects.get_or_create(slug='javascript', defaults={'name': 'JavaScript', 'icon_name': 'JS', 'is_active': True})
        tech_dj, _ = Technology.objects.get_or_create(slug='django', defaults={'name': 'Django', 'icon_name': 'DJ', 'is_active': True})
        tech_go, _ = Technology.objects.get_or_create(slug='go', defaults={'name': 'Go', 'icon_name': 'GO', 'is_active': True})

        def ensure_video(title, file_rel, tech, author, description, duration=14):
            full_path = os.path.join(settings.MEDIA_ROOT, file_rel)
            if not os.path.exists(full_path):
                self.stdout.write(self.style.WARNING(f"  [AVISO] Arquivo nao encontrado em disco: {full_path}"))
            video = Video.objects.filter(video_file=file_rel).first()
            if not video:
                video = Video.objects.filter(title=title, technology=tech).first()
            if video:
                video.title = title
                video.description = description
                video.video_file.name = file_rel
                video.technology = tech
                video.duration_seconds = duration
                video.is_published = True
                video.save()
            else:
                video = Video.objects.create(
                    title=title,
                    description=description,
                    video_file=file_rel,
                    technology=tech,
                    author=author,
                    duration_seconds=duration,
                    is_published=True,
                )
            return video

        def upsert_lesson(course, order, title, content, video, duration=45, existing_lesson=None):
            lesson = existing_lesson or Lesson.objects.filter(course=course, order=order).first()
            if lesson:
                lesson.title = title
                lesson.order = order
                lesson.content = content
                if video is not None:
                    lesson.video = video
                lesson.duration_seconds = duration
                lesson.save()
            else:
                lesson = Lesson.objects.create(
                    course=course,
                    order=order,
                    title=title,
                    content=content,
                    video=video,
                    duration_seconds=duration,
                )
            return lesson

        def upsert_challenge(lesson, order, data):
            ch = Challenge.objects.filter(lesson=lesson, order=order).first()
            if ch:
                for k, v in data.items():
                    setattr(ch, k, v)
                ch.save()
            else:
                ch = Challenge.objects.create(lesson=lesson, order=order, **data)
            return ch

        # =====================================================================
        # 1. CURSO PYTHON: Automação de Processos com Python
        # =====================================================================
        c_py, _ = Course.objects.get_or_create(
            slug='automacao-processos-python',
            defaults={
                'title': 'Automação de Processos com Python',
                'technology': tech_py,
                'instructor': admin_user,
                'level': 'iniciante',
                'is_published': True,
            }
        )
        if c_py:
            if not c_py.technology:
                c_py.technology = tech_py
            author = c_py.instructor or admin_user
            c_py.description = (
                "Formação rápida e prática para eliminar tarefas repetitivas com Python: "
                "filtre dados com List Comprehensions, manipule dicionários com segurança "
                "e automatize leitura de arquivos e relatórios."
            )
            c_py.estimated_minutes = 20
            c_py.is_published = True
            c_py.custom_schedule = (
                "Etapa 1 — List Comprehensions na Prática (6 min)\n"
                "• Assista à pílula de código e substitua loops extensos por expressões diretas.\n"
                "• Resolva o desafio de filtragem de números pares.\n\n"
                "Etapa 2 — Dicionários Seguros com .get() (6 min)\n"
                "• Evite travamentos por KeyError ao ler dados externos e APIs.\n"
                "• Resolva o desafio de acesso seguro com valor padrão.\n\n"
                "Etapa 3 — Automação de Arquivos & Certificado (8 min)\n"
                "• Leia planilhas CSV e arquivos de texto usando Context Managers (with open).\n"
                "• Conclua o desafio final e emita seu Certificado Digital verificável."
            )
            c_py.save()

            v_py1 = ensure_video(
                "List Comprehensions em Python na Prática",
                "videos/pill_python_01_listcomp.mp4",
                tech_py, author,
                "Aprenda a transformar loops for tradicionais em List Comprehensions limpas e eficientes."
            )
            v_py2 = ensure_video(
                "Macetes de Dicionários e Método .get()",
                "videos/pill_python_02_dicts.mp4",
                tech_py, author,
                "Use .get() com valor padrão para evitar KeyError em automações Python."
            )
            v_py3 = ensure_video(
                "Leitura Segura de Arquivos com with open()",
                "videos/pill_python_03_arquivos.mp4",
                tech_py, author,
                "Abra, leia e feche arquivos automaticamente usando Context Managers em Python."
            )

            l1 = upsert_lesson(
                c_py, 1,
                "Loops e List Comprehensions Eficientes",
                (
                    "List Comprehension é uma forma concisa e performática de criar novas listas a partir de "
                    "coleções existentes.\n\n"
                    "Sintaxe base:\n"
                    "  [expressao for item in colecao if condicao]\n\n"
                    "Exemplo prático:\n"
                    "  nums = [1, 2, 3, 4, 5, 6]\n"
                    "  pares = [x for x in nums if x % 2 == 0]  # Resultado: [2, 4, 6]\n\n"
                    "Além de reduzir 4 linhas de loop tradicional para apenas 1, a execução interna em C no Python "
                    "costuma ser mais rápida e legível para automações de dados."
                ),
                v_py1, duration=45
            )
            upsert_challenge(l1, 1, {
                'challenge_type': 'alternativa',
                'title': 'Filtrando números pares com List Comprehension',
                'question_text': 'Qual expressão Python cria corretamente uma lista contendo apenas os números pares de "nums"?',
                'code_snippet': 'nums = [1, 2, 3, 4, 5, 6]\npares = ___',
                'option_a': '[x for x in nums if x % 2 == 0]',
                'option_b': '[for x in nums if x % 2 == 0]',
                'option_c': 'nums.filter(x % 2 == 0)',
                'option_d': '(x for x in nums where x % 2 == 0)',
                'correct_option': 'A',
                'explanation': 'Em Python, a List Comprehension segue exatamente a ordem [expressão for item in iterável if condição].',
                'points': 15,
            })

            l2 = upsert_lesson(
                c_py, 2,
                "Macetes de Dicionários e Tratamento de Erros",
                (
                    "Em scripts de automação que leem JSONs, planilhas ou APIs, uma chave ausente pode interromper "
                    "todo o processo com uma exceção KeyError.\n\n"
                    "Evite acessar diretamente com colchetes quando a chave for opcional:\n"
                    "  cliente['telefone']  # Gera KeyError se não existir!\n\n"
                    "Prefira sempre o método .get(chave, valor_padrao):\n"
                    "  tel = cliente.get('telefone', 'Não informado')\n\n"
                    "Assim, o script continua rodando normalmente e já aplica um valor de fallback seguro."
                ),
                v_py2, duration=45
            )
            upsert_challenge(l2, 1, {
                'challenge_type': 'alternativa',
                'title': 'Evitando KeyError com .get()',
                'question_text': 'Qual é a forma segura de acessar a chave "telefone" em um dicionário "cliente" retornando "N/A" se ela não existir?',
                'code_snippet': 'cliente = {"nome": "Ana", "email": "ana@dev.com"}',
                'option_a': 'cliente.get("telefone", "N/A")',
                'option_b': 'cliente["telefone"] or "N/A"',
                'option_c': 'cliente.find("telefone", "N/A")',
                'option_d': 'cliente.fetch("telefone")',
                'correct_option': 'A',
                'explanation': 'O método .get(chave, padrão) evita o erro KeyError e devolve o valor padrão quando a chave não existe no dicionário.',
                'points': 15,
            })

            l3 = upsert_lesson(
                c_py, 3,
                "Automatizando Leitura de Arquivos e Relatórios",
                (
                    "Ao ler arquivos CSV, logs ou relatórios em Python, sempre utilize o bloco Context Manager "
                    "(with open).\n\n"
                    "Exemplo prático:\n"
                    "  with open('vendas.csv', 'r', encoding='utf-8') as arquivo:\n"
                    "      linhas = arquivo.readlines()\n\n"
                    "Por que usar 'with open'?\n"
                    "• Fecha o arquivo automaticamente ao sair do bloco, mesmo que aconteça uma exceção.\n"
                    "• Evita vazamento de memória e arquivos travados no sistema operacional.\n"
                    "• Mantém o código limpo sem precisar lembrar de chamar arquivo.close()."
                ),
                v_py3, duration=50
            )
            upsert_challenge(l3, 1, {
                'challenge_type': 'alternativa',
                'title': 'Leitura Segura com Context Manager',
                'question_text': 'Qual é a principal vantagem de abrir arquivos com "with open(...) as f:" em vez de apenas "f = open(...)"?',
                'code_snippet': "with open('vendas.csv', 'r', encoding='utf-8') as f:\n    linhas = f.readlines()",
                'option_a': 'Garante que o arquivo seja fechado automaticamente ao final do bloco, mesmo em caso de erro.',
                'option_b': 'Converte automaticamente qualquer arquivo CSV em banco de dados SQL.',
                'option_c': 'Impede que o arquivo seja lido linha por linha.',
                'option_d': 'Apaga o arquivo original depois da leitura.',
                'correct_option': 'A',
                'explanation': 'O gerenciador de contexto (with) invoca __exit__ automaticamente, fechando o descritor do arquivo com segurança.',
                'points': 20,
            })
            self.stdout.write(self.style.SUCCESS(f"Curso enriquecido: {c_py.title} ({c_py.lessons.count()} aulas)"))

        # =====================================================================
        # 2. CURSO JAVASCRIPT: JavaScript Assíncrono Descomplicado
        # =====================================================================
        c_js, _ = Course.objects.get_or_create(
            slug='javascript-assincrono-descomplicado',
            defaults={
                'title': 'JavaScript Assíncrono Descomplicado',
                'technology': tech_js,
                'instructor': admin_user,
                'level': 'intermediario',
                'is_published': True,
            }
        )
        if c_js:
            if not c_js.technology:
                c_js.technology = tech_js
            author = c_js.instructor or admin_user
            c_js.description = (
                "Formação prática para dominar o JavaScript moderno sem travamentos: "
                "escreva código limpo com async/await, consuma APIs REST com fetch "
                "e acelere carregamentos executando requisições em paralelo com Promise.all."
            )
            c_js.estimated_minutes = 20
            c_js.is_published = True
            c_js.custom_schedule = (
                "Etapa 1 — Async / Await sem Callback Hell (6 min)\n"
                "• Entenda como pausar a execução assíncrona e capturar erros com try/catch.\n"
                "• Resolva o desafio de tratamento de erros.\n\n"
                "Etapa 2 — Consumindo APIs REST com Fetch (7 min)\n"
                "• Valide respostas HTTP com response.ok e faça parse com await response.json().\n"
                "• Resolva o desafio prático de consumo de API.\n\n"
                "Etapa 3 — Requisições em Paralelo & Certificado (7 min)\n"
                "• Combine múltiplas Promises simultâneas com Promise.all().\n"
                "• Finalize o desafio e emita seu Certificado Digital."
            )
            c_js.save()

            v_js1 = ensure_video(
                "Async / Await no JavaScript Descomplicado",
                "videos/pill_js_01_async_await.mp4",
                tech_js, author,
                "Domine async/await e trate exceções assíncronas com try/catch de forma limpa."
            )
            v_js2 = ensure_video(
                "Consumindo APIs REST com Fetch Moderno",
                "videos/pill_js_02_fetch_api.mp4",
                tech_js, author,
                "Verifique response.ok e transforme payloads HTTP em JSON no JavaScript moderno."
            )
            v_js3 = ensure_video(
                "Requisições em Paralelo com Promise.all()",
                "videos/pill_js_03_promise_all.mp4",
                tech_js, author,
                "Acelere aplicações disparando chamadas independentes simultaneamente com Promise.all."
            )

            l_js1 = upsert_lesson(
                c_js, 1,
                "Async / Await e Promessas sem Callback Hell",
                (
                    "Funções marcadas com 'async' sempre retornam uma Promise e permitem usar 'await' "
                    "para aguardar operações assíncronas como se fossem código síncrono.\n\n"
                    "Exemplo prático:\n"
                    "  async function buscarPerfil(id) {\n"
                    "    try {\n"
                    "      const res = await fetch(`/api/users/${id}`);\n"
                    "      return await res.json();\n"
                    "    } catch (erro) {\n"
                    "      console.error('Erro na requisição:', erro.message);\n"
                    "    }\n"
                    "  }\n\n"
                    "Usar try / catch ao redor de chamadas await evita erros silenciosos e substitui "
                    "encadeamentos confusos de .then().catch()."
                ),
                v_js1, duration=50
            )
            upsert_challenge(l_js1, 1, {
                'challenge_type': 'alternativa',
                'title': 'Capturando erros com Async / Await',
                'question_text': 'Ao utilizar async/await no JavaScript, qual estrutura é recomendada para capturar erros de uma Promise rejeitada?',
                'code_snippet': 'async function carregarDados() {\n  // Como tratar falhas de rede aqui?\n  const res = await fetch("/api/dados");\n}',
                'option_a': 'Envolver a chamada await em um bloco try { ... } catch (erro) { ... }',
                'option_b': 'Usar um loop while(true) até a resposta chegar',
                'option_c': 'Substituir async por setTimeout()',
                'option_d': 'Apenas colocar return false na última linha',
                'correct_option': 'A',
                'explanation': 'Com async/await, qualquer rejeição de Promise lança uma exceção que é capturada de forma limpa pelo bloco try/catch.',
                'points': 15,
            })

            l_js2 = upsert_lesson(
                c_js, 2,
                "Consumindo APIs REST com Fetch Moderno",
                (
                    "A Fetch API nativa do navegador e do Node.js moderno retorna uma Promise com um objeto Response.\n\n"
                    "Ponto de atenção importante:\n"
                    "O fetch só rejeita automaticamente em falhas de rede. Para erros HTTP (404, 500), "
                    "verifique sempre 'res.ok' antes de converter o corpo com 'await res.json()':\n\n"
                    "  const res = await fetch('/api/cursos');\n"
                    "  if (!res.ok) throw new Error('Falha HTTP');\n"
                    "  const dados = await res.json();"
                ),
                v_js2, duration=45
            )
            upsert_challenge(l_js2, 1, {
                'challenge_type': 'alternativa',
                'title': 'Convertendo resposta HTTP em JSON',
                'question_text': 'Após receber o objeto "res" de uma chamada await fetch(url), qual método converte o corpo JSON em objeto JavaScript?',
                'code_snippet': 'const res = await fetch("/api/cursos");\nif (!res.ok) throw new Error("Erro");\nconst cursos = ___;',
                'option_a': 'await res.json()',
                'option_b': 'JSON.fetch(res)',
                'option_c': 'res.toObject()',
                'option_d': 'res.parseHTML()',
                'correct_option': 'A',
                'explanation': 'O método res.json() lê o stream do corpo da resposta e retorna uma Promise resolvida com o objeto JavaScript.',
                'points': 15,
            })

            l_js3 = upsert_lesson(
                c_js, 3,
                "Requisições em Paralelo com Promise.all",
                (
                    "Quando duas ou mais requisições não dependem uma da outra, fazer 'await' em sequência "
                    "soma o tempo de espera de todas elas.\n\n"
                    "Com Promise.all(), você dispara todas ao mesmo tempo:\n"
                    "  const [perfil, cursos] = await Promise.all([\n"
                    "    fetch('/api/perfil').then(r => r.json()),\n"
                    "    fetch('/api/cursos').then(r => r.json()),\n"
                    "  ]);\n\n"
                    "O tempo total passa a ser apenas o da requisição mais lenta, deixando sua interface muito mais ágil."
                ),
                v_js3, duration=45
            )
            upsert_challenge(l_js3, 1, {
                'challenge_type': 'alternativa',
                'title': 'Acelerando chamadas com Promise.all',
                'question_text': 'Qual método permite aguardar múltiplas Promises independentes sendo executadas em paralelo?',
                'code_snippet': 'const [perfil, cursos] = await ___([reqPerfil, reqCursos]);',
                'option_a': 'Promise.all',
                'option_b': 'Promise.sync',
                'option_c': 'Promise.waitOneByOne',
                'option_d': 'Array.asyncMap',
                'correct_option': 'A',
                'explanation': 'Promise.all recebe um iterável de Promises e resolve com um array contendo todos os resultados em paralelo.',
                'points': 20,
            })
            self.stdout.write(self.style.SUCCESS(f"Curso enriquecido: {c_js.title} ({c_js.lessons.count()} aulas)"))

        # =====================================================================
        # 3. CURSO DJANGO: Arquitetura Backend Ágil com Django
        # =====================================================================
        c_dj, _ = Course.objects.get_or_create(
            slug='arquitetura-backend-agil-django',
            defaults={
                'title': 'Arquitetura Backend Ágil com Django',
                'technology': tech_dj,
                'instructor': admin_user,
                'level': 'intermediario',
                'is_published': True,
            }
        )
        if c_dj:
            if not c_dj.technology:
                c_dj.technology = tech_dj
            author = c_dj.instructor or admin_user
            c_dj.description = (
                "Estruture backends Django prontos para produção desde o dia 1: "
                "configure Custom User Model com login por e-mail, elimine gargalos N+1 no ORM "
                "com select_related e proteja suas views com boas práticas de segurança."
            )
            c_dj.estimated_minutes = 20
            c_dj.is_published = True
            c_dj.custom_schedule = (
                "Etapa 1 — Custom User Model no Dia 1 (6 min)\n"
                "• Herde de AbstractUser e configure AUTH_USER_MODEL antes do primeiro migrate.\n"
                "• Resolva o desafio de arquitetura de autenticação.\n\n"
                "Etapa 2 — Performance no ORM com select_related (7 min)\n"
                "• Identifique e elimine consultas N+1 usando SQL JOIN automático do Django.\n"
                "• Resolva o desafio de otimização de queries.\n\n"
                "Etapa 3 — Views Seguras & Certificado (7 min)\n"
                "• Aplique @login_required, get_object_or_404 e validação de propriedade.\n"
                "• Finalize o desafio e emita seu Certificado Digital."
            )
            c_dj.save()

            v_dj1 = ensure_video(
                "Custom User Model no Django sem dor",
                "videos/pill_django_01_custom_user.mp4",
                tech_dj, author,
                "Configure AUTH_USER_MODEL no início do projeto para autenticação flexível por e-mail."
            )
            v_dj2 = ensure_video(
                "Otimização de Queries com select_related",
                "videos/pill_django_02_select_related.mp4",
                tech_dj, author,
                "Elimine o problema N+1 no Django ORM carregando ForeignKeys em 1 única query."
            )
            v_dj3 = ensure_video(
                "Views Seguras e Controle de Acesso no Django",
                "videos/pill_django_03_views_seguras.mp4",
                tech_dj, author,
                "Proteja rotas com @login_required, get_object_or_404 e verificação de permissão."
            )

            l_dj1 = upsert_lesson(
                c_dj, 1,
                "Custom User Model sem dor de cabeça",
                (
                    "A documentação oficial do Django recomenda definir um modelo de usuário customizado "
                    "(AUTH_USER_MODEL) logo no início do projeto, antes de rodar o primeiro 'migrate'.\n\n"
                    "Exemplo prático (accounts/models.py):\n"
                    "  class User(AbstractUser):\n"
                    "      email = models.EmailField(unique=True)\n"
                    "      USERNAME_FIELD = 'email'\n\n"
                    "E no settings.py:\n"
                    "  AUTH_USER_MODEL = 'accounts.User'\n\n"
                    "Isso evita refatorações traumáticas no banco quando o sistema precisar de login por e-mail "
                    "ou campos adicionais no usuário."
                ),
                v_dj1, duration=50
            )
            upsert_challenge(l_dj1, 1, {
                'challenge_type': 'alternativa',
                'title': 'Configuração do AUTH_USER_MODEL',
                'question_text': 'Por que o Django recomenda configurar um Custom User Model (AUTH_USER_MODEL) antes da primeira migração?',
                'code_snippet': "# settings.py\nAUTH_USER_MODEL = 'accounts.User'",
                'option_a': 'Porque alterar o modelo de usuário depois das migrações iniciais quebra referências de ForeignKey no banco.',
                'option_b': 'Porque o Django não possui tabela de usuários padrão.',
                'option_c': 'Para desativar o painel administrativo (/admin).',
                'option_d': 'Para dispensar o uso de senhas criptografadas.',
                'correct_option': 'A',
                'explanation': 'Como várias tabelas internas (admin, sessões, permissões) apontam para AUTH_USER_MODEL, defini-lo no dia 1 evita conflitos complexos de migração.',
                'points': 20,
            })

            l_dj2 = upsert_lesson(
                c_dj, 2,
                "Otimização de Queries com select_related",
                (
                    "O problema de queries N+1 acontece quando você lista N objetos e, dentro do loop/template, "
                    "acessa uma ForeignKey relacionada — disparando 1 consulta extra no banco para cada item.\n\n"
                    "Solução limpa no Django ORM:\n"
                    "  cursos = Course.objects.select_related('technology', 'instructor').filter(is_published=True)\n\n"
                    "Regra rápida:\n"
                    "• Use select_related() para relações ForeignKey e OneToOne (faz SQL JOIN em 1 query).\n"
                    "• Use prefetch_related() para relações ManyToMany e ForeignKey reversa."
                ),
                v_dj2, duration=45
            )
            upsert_challenge(l_dj2, 1, {
                'challenge_type': 'alternativa',
                'title': 'Eliminando Queries N+1 no ORM',
                'question_text': 'Qual método do Django ORM carrega relações ForeignKey antecipadamente em uma única query SQL JOIN?',
                'code_snippet': "cursos = Course.objects.___('technology', 'instructor')",
                'option_a': 'select_related',
                'option_b': 'join_now',
                'option_c': 'load_all_tables',
                'option_d': 'cache_fk',
                'correct_option': 'A',
                'explanation': 'select_related() executa um SQL JOIN e já traz os objetos relacionados de ForeignKey/OneToOne em uma única ida ao banco.',
                'points': 15,
            })

            l_dj3 = upsert_lesson(
                c_dj, 3,
                "Views Seguras e Controle de Acesso",
                (
                    "Segurança em aplicações web começa na camada de views:\n\n"
                    "1. Exija autenticação com @login_required nas rotas privadas.\n"
                    "2. Use get_object_or_404(Model, ...) para retornar HTTP 404 limpo em vez de erro 500.\n"
                    "3. Sempre valide se request.user é o dono (ownership) antes de editar ou excluir registros.\n"
                    "4. Inclua {% csrf_token %} em todo formulário POST.\n\n"
                    "Essas 4 medidas protegem contra acessos indevidos (IDOR) e ataques CSRF."
                ),
                v_dj3, duration=45
            )
            upsert_challenge(l_dj3, 1, {
                'challenge_type': 'alternativa',
                'title': 'Proteção de Views e Ownership',
                'question_text': 'Qual boa prática garante que apenas o autor de um curso consiga editá-lo em uma view Django?',
                'code_snippet': "@login_required\ndef editar_curso(request, slug):\n    curso = get_object_or_404(Course, slug=slug)",
                'option_a': 'Verificar explicitamente se request.user == curso.instructor (ou is_superuser) antes de salvar.',
                'option_b': 'Apenas ocultar o botão Editar no HTML sem validar no backend.',
                'option_c': 'Usar método GET para salvar as alterações no banco.',
                'option_d': 'Remover o decorator @login_required da view.',
                'correct_option': 'A',
                'explanation': 'Validações de autorização devem sempre ocorrer no backend conferindo o dono do recurso, nunca apenas ocultando botões na interface.',
                'points': 20,
            })
            self.stdout.write(self.style.SUCCESS(f"Curso enriquecido: {c_dj.title} ({c_dj.lessons.count()} aulas)"))

        # =====================================================================
        # 4. CURSO GO: Como um Algoritmo Toma Decisões (5 aulas completas!)
        # =====================================================================
        c_go, _ = Course.objects.get_or_create(
            slug='como-um-algoritmo-toma-decisoes',
            defaults={
                'title': 'Como um Algoritmo Toma Decisões',
                'description': (
                    'Aprenda lógica de programação do zero em 5 aulas rápidas: algoritmos, '
                    'variáveis, condicionais, laços de repetição e um projeto prático para '
                    'dar seus primeiros passos no código.'
                ),
                'technology': tech_go,
                'instructor': admin_user,
                'level': 'iniciante',
                'is_published': True,
            }
        )
        if c_go:
            if not c_go.technology:
                c_go.technology = tech_go
            author = c_go.instructor or admin_user
            c_go.estimated_minutes = 25
            c_go.is_published = True
            c_go.custom_schedule = (
                "Aula 1 — Como um Algoritmo Toma Decisões (5 min)\n"
                "• Entenda entrada, processamento, condição lógica e saída.\n\n"
                "Aula 2 — Variáveis e Tipos de Dados em Go (5 min)\n"
                "• Armazene textos, números e booleanos usando o operador :=.\n\n"
                "Aula 3 — Estruturas Condicionais: if, else e switch (5 min)\n"
                "• Crie desvios de fluxo conforme regras reais de negócio.\n\n"
                "Aula 4 — Laços de Repetição com for (5 min)\n"
                "• Repita verificações automaticamente sem duplicar código.\n\n"
                "Aula 5 — Projeto Prático: Simulador de Decisões & Certificado (5 min)\n"
                "• Una variáveis, loops e condicionais em um algoritmo completo e emita seu Certificado Digital."
            )
            c_go.save()

            # Aula 1: PRESERVA o vídeo real enviado pelo usuário (V8) se existir, senão cria aula 1 completa
            l_go1 = Lesson.objects.filter(course=c_go, order=1).first()
            go1_content = (
                "Um algoritmo é uma sequência finita e lógica de passos para resolver um problema: "
                "ele recebe uma Entrada (dados), executa o Processamento (operações e decisões) "
                "e gera uma Saída (resultado).\n\n"
                "Para tomar decisões diferentes conforme os dados recebidos, utilizamos Estruturas "
                "Condicionais — elas avaliam se uma condição é verdadeira ou falsa e definem qual "
                "caminho de execução o programa deve seguir."
            )
            if l_go1:
                l_go1.content = go1_content
                if not l_go1.video:
                    l_go1.video = ensure_video(
                        "Como um Algoritmo Toma Decisões",
                        "videos/pill_go_03_condicionais.mp4",
                        tech_go, author,
                        "Entenda como algoritmos avaliam condições para tomar decisões."
                    )
                l_go1.save()
                ch_go1 = Challenge.objects.filter(lesson=l_go1).first()
                if ch_go1 and not ch_go1.option_d:
                    ch_go1.option_d = 'Comentário de texto'
                    if not ch_go1.explanation or ch_go1.explanation == 'Resposta validada pelo instrutor.':
                        ch_go1.explanation = 'A estrutura condicional (como if/else) avalia expressões lógicas e decide qual operação o algoritmo deve executar.'
                    ch_go1.save()
            else:
                v_go1 = ensure_video(
                    "Como um Algoritmo Toma Decisões",
                    "videos/pill_go_03_condicionais.mp4",
                    tech_go, author,
                    "Entenda como algoritmos avaliam condições para tomar decisões."
                )
                l_go1 = upsert_lesson(c_go, 1, "Como um Algoritmo Toma Decisões", go1_content, v_go1, duration=45)
                upsert_challenge(l_go1, 1, {
                    'challenge_type': 'alternativa',
                    'title': 'Desafiando Você!',
                    'question_text': 'Tendo em vista o funcionamento dos Algoritmos, qual é a parte responsável por decidir qual operação executar conforme uma condição?',
                    'option_a': 'Consoante',
                    'option_b': 'Entrada',
                    'option_c': 'Estrutura Condicional',
                    'option_d': 'Comentário de texto',
                    'correct_option': 'C',
                    'explanation': 'A estrutura condicional (como if/else) avalia expressões lógicas e decide qual operação o algoritmo deve executar.',
                    'points': 10,
                })

            v_go2 = ensure_video(
                "Variáveis e Tipos de Dados em Go",
                "videos/pill_go_02_variaveis.mp4",
                tech_go, author,
                "Declare variáveis de forma limpa em Go usando inferência de tipo com :=."
            )
            v_go3 = ensure_video(
                "Estruturas Condicionais if, else e switch em Go",
                "videos/pill_go_03_condicionais.mp4",
                tech_go, author,
                "Controle decisões no seu algoritmo Go com if, else if, else e switch."
            )
            v_go4 = ensure_video(
                "Laços de Repetição com for em Go",
                "videos/pill_go_04_loops.mp4",
                tech_go, author,
                "Domine o laço for — a estrutura única de repetição da linguagem Go."
            )
            v_go5 = ensure_video(
                "Projeto Prático: Simulador de Decisões em Go",
                "videos/pill_go_05_projeto.mp4",
                tech_go, author,
                "Combine slices, for e if/else para automatizar decisões em um projeto prático Go."
            )

            l_go2 = upsert_lesson(
                c_go, 2,
                "Variáveis e Tipos de Dados em Go",
                (
                    "Variáveis guardam os dados que o algoritmo usa para tomar decisões. "
                    "Em Go, a tipagem é forte, mas você pode declarar e inicializar rapidamente com ':=':\n\n"
                    "  nome := \"Karol\"   // string (texto)\n"
                    "  nota := 9          // int (número inteiro)\n"
                    "  ativo := true      // bool (verdadeiro ou falso)\n\n"
                    "O compilador infere o tipo automaticamente e garante que você não misture tipos por acidente."
                ),
                v_go2, duration=45
            )
            upsert_challenge(l_go2, 1, {
                'challenge_type': 'alternativa',
                'title': 'Declaração curta de variáveis em Go',
                'question_text': 'Qual operador em Go declara uma nova variável e infere automaticamente o seu tipo a partir do valor?',
                'code_snippet': 'func main() {\n    nota ___ 9\n}',
                'option_a': ':=',
                'option_b': '==',
                'option_c': '->',
                'option_d': '=>',
                'correct_option': 'A',
                'explanation': 'Em Go, o operador := (short variable declaration) cria a variável e já define seu tipo automaticamente.',
                'points': 15,
            })

            l_go3 = upsert_lesson(
                c_go, 3,
                "Condicionais com if, else e switch",
                (
                    "As estruturas condicionais permitem que o algoritmo escolha caminhos diferentes:\n\n"
                    "  if nota >= 7 {\n"
                    "      fmt.Println(\"Aprovado!\")\n"
                    "  } else if nota >= 5 {\n"
                    "      fmt.Println(\"Recuperação\")\n"
                    "  } else {\n"
                    "      fmt.Println(\"Reprovado\")\n"
                    "  }\n\n"
                    "Observe que em Go não é preciso colocar parênteses em volta da condição, "
                    "mas as chaves { } são sempre obrigatórias."
                ),
                v_go3, duration=45
            )
            upsert_challenge(l_go3, 1, {
                'challenge_type': 'alternativa',
                'title': 'Fluxo de decisão com if / else',
                'question_text': 'No código Go abaixo, qual será a saída impressa se a variável "nota" valer 6?',
                'code_snippet': 'nota := 6\nif nota >= 7 {\n    fmt.Println("Aprovado")\n} else if nota >= 5 {\n    fmt.Println("Recuperação")\n} else {\n    fmt.Println("Reprovado")\n}',
                'option_a': 'Aprovado',
                'option_b': 'Recuperação',
                'option_c': 'Reprovado',
                'option_d': 'Erro de compilação',
                'correct_option': 'B',
                'explanation': 'Como 6 não é >= 7, o algoritmo testa a segunda condição (6 >= 5), que é verdadeira, imprimindo "Recuperação".',
                'points': 15,
            })

            l_go4 = upsert_lesson(
                c_go, 4,
                "Laços de Repetição com for",
                (
                    "Quando precisamos repetir uma ação várias vezes, usamos laços de repetição. "
                    "Go tem uma vantagem muito simples: existe apenas uma palavra-chave para loops — o 'for'.\n\n"
                    "Exemplo clássico:\n"
                    "  for i := 1; i <= 3; i++ {\n"
                    "      fmt.Println(\"Passo:\", i)\n"
                    "  }\n\n"
                    "Você também pode percorrer listas (slices) facilmente usando 'for _, item := range lista'."
                ),
                v_go4, duration=45
            )
            upsert_challenge(l_go4, 1, {
                'challenge_type': 'alternativa',
                'title': 'Repetições na linguagem Go',
                'question_text': 'Qual palavra-chave é utilizada na linguagem Go para criar qualquer tipo de laço de repetição?',
                'code_snippet': '___ i := 1; i <= 5; i++ {\n    fmt.Println(i)\n}',
                'option_a': 'for',
                'option_b': 'while',
                'option_c': 'repeat',
                'option_d': 'foreach',
                'correct_option': 'A',
                'explanation': 'Go não possui while ou do-while separados: a palavra-chave "for" cobre todos os formatos de repetição.',
                'points': 15,
            })

            l_go5 = upsert_lesson(
                c_go, 5,
                "Projeto Prático: Simulador de Decisões",
                (
                    "Agora juntamos tudo o que aprendemos em um mini-projeto real de classificação automática:\n\n"
                    "  notas := []int{9, 6, 8}\n"
                    "  for _, n := range notas {\n"
                    "      if n >= 7 {\n"
                    "          fmt.Println(n, \"-> Aprovado\")\n"
                    "      } else {\n"
                    "          fmt.Println(n, \"-> Revisar\")\n"
                    "      }\n"
                    "  }\n\n"
                    "Com apenas 8 linhas de código, o algoritmo percorre qualquer quantidade de alunos "
                    "e toma decisões automáticas para cada um deles!"
                ),
                v_go5, duration=50
            )
            upsert_challenge(l_go5, 1, {
                'challenge_type': 'alternativa',
                'title': 'Decisão automatizada em lote',
                'question_text': 'No simulador com "notas := []int{9, 6, 8}", quantas notas recebem o status "Aprovado" (nota >= 7)?',
                'code_snippet': 'notas := []int{9, 6, 8}\nfor _, n := range notas {\n    if n >= 7 { fmt.Println("Aprovado") }\n}',
                'option_a': '2 notas (9 e 8)',
                'option_b': '1 nota (apenas 9)',
                'option_c': '3 notas (todas)',
                'option_d': 'Nenhuma nota',
                'correct_option': 'A',
                'explanation': 'O laço percorre 9 (aprovado), 6 (revisar) e 8 (aprovado), totalizando 2 aprovações.',
                'points': 20,
            })
            self.stdout.write(self.style.SUCCESS(f"Curso enriquecido: {c_go.title} ({c_go.lessons.count()} aulas)"))

        self.stdout.write(self.style.SUCCESS("Todos os cursos cadastrados foram atualizados com formação rápida completa!"))
