# detection/views.py

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from .forms import LeafUploadForm
from .models import DiseaseDetection
from .ml.model import predict_disease


@login_required(login_url='/accounts/login/')
def index(request):
    if request.method == 'POST':
        form = LeafUploadForm(request.POST, request.FILES)
        if form.is_valid():
            detection = form.save(commit=False)
            detection.user = request.user  # associate with logged-in user
            detection.save()

            try:
                result = predict_disease(detection.image.path)
                detection.plant_name = result['plant_name']
                detection.disease_name = result['disease_name']
                detection.confidence = result['confidence']
                detection.is_healthy = result['is_healthy']
                detection.recommendations = result['recommendations']
                detection.save()
                return redirect('result', pk=detection.pk)

            except Exception as e:
                detection.delete()
                messages.error(request, f'Analysis failed: {str(e)}. Please try again.')
                return redirect('index')
        else:
            messages.error(request, 'Invalid image file. Please upload a JPG, PNG, or WebP image.')
    else:
        form = LeafUploadForm()

    recent = DiseaseDetection.objects.filter(user=request.user).order_by('-created_at')[:6]
    return render(request, 'detection/index.html', {'form': form, 'recent': recent})


@login_required
def result(request, pk):
    detection = get_object_or_404(DiseaseDetection, pk=pk, user=request.user)
    history = DiseaseDetection.objects.filter(user=request.user).exclude(pk=pk).order_by('-created_at')[:4]
    return render(request, 'detection/result.html', {
        'detection': detection,
        'history': history,
    })


@login_required
def history(request):
    detections = DiseaseDetection.objects.filter(user=request.user).order_by('-created_at')

    # Filter by plant name if query param provided
    plant_filter = request.GET.get('plant', '')
    if plant_filter:
        detections = detections.filter(plant_name__icontains=plant_filter)

    # Filter by health status
    status_filter = request.GET.get('status', '')
    if status_filter == 'healthy':
        detections = detections.filter(is_healthy=True)
    elif status_filter == 'diseased':
        detections = detections.filter(is_healthy=False)

    # Summary stats
    total = detections.count()
    healthy_count = detections.filter(is_healthy=True).count()
    diseased_count = detections.filter(is_healthy=False).count()

    return render(request, 'detection/history.html', {
        'detections': detections,
        'total': total,
        'healthy_count': healthy_count,
        'diseased_count': diseased_count,
        'plant_filter': plant_filter,
        'status_filter': status_filter,
    })


@login_required
def delete_detection(request, pk):
    detection = get_object_or_404(DiseaseDetection, pk=pk, user=request.user)
    if request.method == 'POST':
        detection.image.delete(save=False)  # delete image file from disk
        detection.delete()
        messages.success(request, 'Detection record deleted successfully.')
    return redirect('history')


@login_required
def api_predict(request):
    """REST API endpoint — returns JSON prediction for uploaded leaf image"""
    if request.method != 'POST':
        return JsonResponse({'success': False, 'error': 'Only POST method allowed.'}, status=405)

    if not request.FILES.get('image'):
        return JsonResponse({'success': False, 'error': 'No image file provided.'}, status=400)

    form = LeafUploadForm(request.POST, request.FILES)
    if not form.is_valid():
        return JsonResponse({'success': False, 'error': 'Invalid image file.'}, status=400)

    try:
        detection = form.save(commit=False)
        detection.user = request.user
        detection.save()

        result = predict_disease(detection.image.path)
        detection.plant_name = result['plant_name']
        detection.disease_name = result['disease_name']
        detection.confidence = result['confidence']
        detection.is_healthy = result['is_healthy']
        detection.recommendations = result['recommendations']
        detection.save()

        return JsonResponse({
            'success': True,
            'id': detection.pk,
            'plant_name': result['plant_name'],
            'disease_name': result['disease_name'],
            'confidence': result['confidence'],
            'is_healthy': result['is_healthy'],
            'recommendations': result['recommendations'],
            'image_url': request.build_absolute_uri(detection.image.url),
            'result_url': request.build_absolute_uri(f'/result/{detection.pk}/'),
        })

    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)