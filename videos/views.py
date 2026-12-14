import json
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.db.models import Q
from django.urls import reverse
from .models import Technology, Video, VideoLike, VideoComment, VideoNote, VideoTrustVote
from .forms import VideoPublishForm


@login_required
def feed_view(request):
    """
    Feed principal de micro-vídeos verticais (formato TikTok 9:16)
    com suporte a filtragem dinâmica por tecnologia, busca textual, curtidas
    e selo/votos de conteúdo confiável (Onda 7 - #29).
    """
    tech_slug = request.GET.get('tech', '').strip()
    query = request.GET.get('q', '').strip()
    
    technologies = Technology.objects.filter(is_active=True).order_by('name')
    videos = Video.objects.filter(is_published=True).select_related('technology', 'author').prefetch_related(
        'likes', 'lessons', 'comments', 'trust_votes__user__profile'
    )

    current_technology = None
    if tech_slug:
        videos = videos.filter(technology__slug=tech_slug)
        current_technology = technologies.filter(slug=tech_slug).first()

    if query:
        videos = videos.filter(
            Q(title__icontains=query) | Q(description__icontains=query) | Q(technology__name__icontains=query)
        )

    liked_video_ids = set(
        VideoLike.objects.filter(user=request.user).values_list('video_id', flat=True)
    )

    trusted_video_ids = set(
        VideoTrustVote.objects.filter(user=request.user, is_trusted=True).values_list('video_id', flat=True)
    )

    return render(request, 'videos/feed.html', {
        'videos': videos,
        'technologies': technologies,
        'current_tech': tech_slug,
        'current_technology': current_technology,
        'query': query,
        'liked_video_ids': liked_video_ids,
        'trusted_video_ids': trusted_video_ids,
    })


@login_required
def publish_video_view(request):
    """
    Tela e processamento de publicação (upload) de novo micro-vídeo no feed (Onda 3)
    com disparo automático de alerta/notificação para outros membros (Onda 5 - #23).
    """
    if request.method == 'POST':
        form = VideoPublishForm(request.POST, request.FILES)
        if form.is_valid():
            video = form.save(commit=False)
            video.author = request.user
            video.is_published = True
            video.save()

            # Disparo de Notificações / Alerta no Sininho direcionado e escalável
            # Notifica apenas usuários matriculados em cursos da tecnologia,
            # ou com especialidade cadastrada no perfil, ou instrutores da tecnologia.
            from accounts.models import User, Notification, Profile
            from courses.models import Enrollment, Course

            author_name = request.user.first_name or request.user.username
            video_share_url = reverse('video_detail', kwargs={'video_id': video.id})
            
            enrolled_user_ids = set()
            specialty_user_ids = set()
            mentor_user_ids = set()

            if video.technology:
                enrolled_user_ids = set(
                    Enrollment.objects.filter(
                        is_active=True,
                        course__technology=video.technology
                    ).exclude(user=request.user).values_list('user_id', flat=True)
                )

                specialty_user_ids = set(
                    Profile.objects.filter(
                        specialties__icontains=video.technology.name
                    ).exclude(user=request.user).values_list('user_id', flat=True)
                )

                mentor_user_ids = set(
                    Course.objects.filter(
                        technology=video.technology
                    ).exclude(instructor=request.user).values_list('instructor_id', flat=True)
                )

            target_user_ids = enrolled_user_ids | specialty_user_ids | mentor_user_ids
            target_users = User.objects.filter(id__in=target_user_ids, is_active=True)

            notifications = [
                Notification(
                    user=u,
                    title=f"Nova pílula de {video.technology.name if video.technology else 'Código'}!",
                    message=f"{author_name} publicou '{video.title}'. Assista agora!",
                    link=video_share_url,
                    icon='🎬'
                )
                for u in target_users
            ]
            if notifications:
                Notification.objects.bulk_create(notifications)

            messages.success(request, f"Vídeo '{video.title}' publicado com sucesso no Feed!")
            return redirect('feed')
    else:
        form = VideoPublishForm()

    return render(request, 'videos/publish.html', {
        'form': form,
    })


@login_required
def toggle_video_like_view(request, video_id):
    """
    Alterna curtida (like/unlike) do usuário autenticado em um vídeo do feed (Onda 3).
    Suporta resposta JSON para atualização instantânea sem recarregar a página.
    """
    if request.method != 'POST':
        return redirect('feed')

    video = get_object_or_404(Video, id=video_id, is_published=True)
    like_obj, created = VideoLike.objects.get_or_create(user=request.user, video=video)

    if not created:
        like_obj.delete()
        liked = False
    else:
        liked = True

    likes_count = video.likes.count()

    if request.headers.get('x-requested-with') == 'XMLHttpRequest' or request.content_type == 'application/json':
        return JsonResponse({
            'status': 'success',
            'liked': liked,
            'likes_count': likes_count,
            'video_id': video.id,
        })

    return redirect('feed')


def video_detail_view(request, video_id):
    """
    Página individual de compartilhamento de vídeo público (Onda 5 - #22)
    com aba de comentários técnicos (Onda 6 - #24), anotações privadas (Onda 7 - #28)
    e selo/votos de conteúdo confiável (Onda 7 - #29).
    """
    video = get_object_or_404(
        Video.objects.select_related('technology', 'author').prefetch_related(
            'likes', 'lessons', 'comments__user__profile', 'trust_votes__user__profile'
        ),
        id=video_id,
        is_published=True
    )
    
    # Incrementa contador de visualizações
    Video.objects.filter(id=video.id).update(views_count=video.views_count + 1)
    video.views_count += 1

    is_liked = False
    user_note = None
    user_has_trusted = False

    if request.user.is_authenticated:
        is_liked = VideoLike.objects.filter(user=request.user, video=video).exists()
        user_note = VideoNote.objects.filter(user=request.user, video=video).first()
        user_has_trusted = VideoTrustVote.objects.filter(user=request.user, video=video, is_trusted=True).exists()

    # Contexto de Mini-Curso caso esta pílula pertença a uma trilha
    from courses.models import Lesson, Enrollment, LessonProgress, Certificate
    lesson_param = request.GET.get('lesson')
    course_lesson = None
    if lesson_param and str(lesson_param).isdigit():
        course_lesson = Lesson.objects.select_related('course', 'course__instructor').prefetch_related('challenges').filter(
            id=int(lesson_param), video=video
        ).first()
    if not course_lesson:
        course_lesson = video.lessons.select_related('course', 'course__instructor').prefetch_related('challenges').order_by('order', 'id').first()

    course_ctx = {}
    if course_lesson:
        course = course_lesson.course
        next_lesson = Lesson.objects.select_related('video').filter(
            course=course, order__gt=course_lesson.order
        ).order_by('order', 'id').first()
        prev_lesson = Lesson.objects.select_related('video').filter(
            course=course, order__lt=course_lesson.order
        ).order_by('-order', '-id').first()

        is_enrolled = False
        lesson_is_completed = False
        completed_count, total_count, progress_pct = (0, course.lessons.count(), 0)
        existing_certificate = None
        if request.user.is_authenticated:
            is_enrolled = Enrollment.objects.filter(user=request.user, course=course, is_active=True).exists()
            lesson_is_completed = LessonProgress.objects.filter(
                user=request.user, lesson=course_lesson, is_completed=True
            ).exists()
            completed_count, total_count, progress_pct = course.get_user_progress(request.user)
            existing_certificate = Certificate.objects.filter(user=request.user, course=course).first()

        course_ctx = {
            'course_lesson': course_lesson,
            'course': course,
            'course_next_lesson': next_lesson,
            'course_prev_lesson': prev_lesson,
            'course_is_enrolled': is_enrolled,
            'lesson_is_completed': lesson_is_completed,
            'course_completed_count': completed_count,
            'course_total_lessons': total_count,
            'course_progress_pct': progress_pct,
            'course_completed': (total_count > 0 and completed_count >= total_count),
            'course_certificate': existing_certificate,
            'from_course': bool(lesson_param),
        }

    comments = video.comments.select_related('user', 'user__profile').order_by('created_at')
    absolute_url = request.build_absolute_uri()

    context = {
        'video': video,
        'is_liked': is_liked,
        'comments': comments,
        'user_note': user_note,
        'user_has_trusted': user_has_trusted,
        'absolute_url': absolute_url,
    }
    context.update(course_ctx)
    return render(request, 'videos/video_detail.html', context)


@login_required
def add_video_comment_view(request, video_id):
    """
    Adiciona um comentário ou dúvida técnica na pílula de vídeo (Onda 6 - #24).
    Dispara notificação para o criador do vídeo se for outro usuário.
    """
    if request.method != 'POST':
        return redirect('video_detail', video_id=video_id)

    video = get_object_or_404(Video, id=video_id, is_published=True)
    content = request.POST.get('content', '').strip()

    if request.content_type == 'application/json':
        try:
            data = json.loads(request.body)
            content = data.get('content', content).strip()
        except Exception:
            pass

    if not content:
        if request.headers.get('x-requested-with') == 'XMLHttpRequest' or request.content_type == 'application/json':
            return JsonResponse({'status': 'error', 'message': 'O comentário não pode ser vazio.'}, status=400)
        messages.error(request, "O comentário não pode ser vazio.")
        return redirect('video_detail', video_id=video_id)

    comment = VideoComment.objects.create(
        video=video,
        user=request.user,
        content=content
    )

    # Dispara alerta para o criador da pílula se quem comentou não foi ele mesmo (#23/#24)
    if video.author != request.user:
        from accounts.models import Notification
        author_name = request.user.first_name or request.user.username
        Notification.objects.create(
            user=video.author,
            title="💬 Novo comentário no seu vídeo!",
            message=f"{author_name} comentou na pílula '{video.title}': \"{content[:60]}{'...' if len(content)>60 else ''}\"",
            link=reverse('video_detail', kwargs={'video_id': video.id}),
            icon='💬'
        )

    if request.headers.get('x-requested-with') == 'XMLHttpRequest' or request.content_type == 'application/json':
        user_name = request.user.first_name or request.user.username
        initial = (user_name[:1] or 'D').upper()
        avatar_url = request.user.profile.avatar.url if hasattr(request.user, 'profile') and request.user.profile.avatar else None
        return JsonResponse({
            'status': 'success',
            'comment_id': comment.id,
            'user_name': user_name,
            'user_initial': initial,
            'avatar_url': avatar_url,
            'content': comment.content,
            'created_at': comment.created_at.strftime('%d/%m/%Y às %H:%M'),
            'comments_count': video.comments.count(),
        })

    messages.success(request, "Comentário publicado com sucesso!")
    return redirect('video_detail', video_id=video_id)


@login_required
def save_video_note_view(request, video_id):
    """
    Salva ou atualiza a anotação privada do aluno no vídeo (Onda 7 - #28).
    Apenas o próprio aluno pode ver ou editar.
    """
    if request.method != 'POST':
        return redirect('video_detail', video_id=video_id)

    video = get_object_or_404(Video, id=video_id, is_published=True)
    content = request.POST.get('content', '')

    if request.content_type == 'application/json':
        try:
            data = json.loads(request.body)
            content = data.get('content', content)
        except Exception:
            pass

    content = content.strip()

    note, created = VideoNote.objects.get_or_create(user=request.user, video=video)
    note.content = content
    note.save()

    if request.headers.get('x-requested-with') == 'XMLHttpRequest' or request.content_type == 'application/json':
        return JsonResponse({
            'status': 'success',
            'content': note.content,
            'updated_at': note.updated_at.strftime('%d/%m às %H:%M'),
            'message': 'Anotação salva com sucesso!',
        })

    messages.success(request, "Anotação privada salva com sucesso!")
    return redirect('video_detail', video_id=video_id)


@login_required
def toggle_trust_vote_view(request, video_id):
    """
    Alterna o voto de Conteúdo Confiável do usuário no vídeo (Onda 7 - #29).
    Dispara notificação para o autor quando o vídeo for validado.
    """
    if request.method != 'POST':
        return redirect('video_detail', video_id=video_id)

    video = get_object_or_404(Video, id=video_id, is_published=True)
    vote, created = VideoTrustVote.objects.get_or_create(user=request.user, video=video)

    if not created:
        vote.delete()
        is_trusted = False
    else:
        vote.is_trusted = True
        vote.save()
        is_trusted = True

        # Dispara notificação para o criador do vídeo caso seja outro dev
        if video.author != request.user:
            from accounts.models import Notification
            evaluator_name = request.user.first_name or request.user.username
            is_mentor = hasattr(request.user, 'profile') and request.user.profile.is_mentor
            mentor_badge = " (Mentor)" if is_mentor else ""
            Notification.objects.create(
                user=video.author,
                title="🛡️ Selo de Confiança Recebido!",
                message=f"{evaluator_name}{mentor_badge} validou sua pílula '{video.title}' como Conteúdo Confiável!",
                link=reverse('video_detail', kwargs={'video_id': video.id}),
                icon='🛡️'
            )

    trust_count = video.trust_count
    is_verified_content = video.is_trusted_content

    if request.headers.get('x-requested-with') == 'XMLHttpRequest' or request.content_type == 'application/json':
        return JsonResponse({
            'status': 'success',
            'is_trusted': is_trusted,
            'trust_count': trust_count,
            'is_verified_content': is_verified_content,
        })

    messages.success(request, "Voto de confiabilidade registrado com sucesso!")
    return redirect('video_detail', video_id=video_id)
