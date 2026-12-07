from django.http import HttpResponseForbidden


def prose_attachment_disabled(request):
    return HttpResponseForbidden("Attachment uploads are disabled.")
