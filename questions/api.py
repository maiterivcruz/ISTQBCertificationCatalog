from django.views.decorators.csrf import csrf_protect
from django.utils.text import slugify
from rest_framework import serializers, status
from rest_framework.decorators import api_view, parser_classes
from rest_framework.parsers import JSONParser
from rest_framework.response import Response

from .models import ExamStructure, Question
from .templatetags.question_filters import format_roman_numerals
from .views import CERTIFICATIONS, _find_cert, _parse_question


class CertificationSerializer(serializers.Serializer):
    id = serializers.CharField()
    title = serializers.CharField()
    short = serializers.CharField()
    description = serializers.CharField()
    category = serializers.CharField()
    category_slug = serializers.CharField()


class CertificationFilterSerializer(serializers.Serializer):
    category = serializers.CharField(required=False)


@api_view(['GET'])
def certification_list(request):
    filters = CertificationFilterSerializer(data=request.query_params.dict())
    filters.is_valid(raise_exception=True)
    category = filters.validated_data.get('category')
    category_slug = slugify(category) if category is not None else None
    certifications = [
        {**cert, 'category': section['category'], 'category_slug': slugify(section['category'])}
        for section in CERTIFICATIONS
        if category_slug is None or slugify(section['category']) == category_slug
        for cert in section['items']
    ]
    return Response(CertificationSerializer(certifications, many=True).data)


class ExamSubmissionSerializer(serializers.Serializer):
    answers = serializers.DictField(
        child=serializers.ListField(
            child=serializers.ChoiceField(choices=['a', 'b', 'c', 'd', 'e']),
            allow_empty=True,
        ),
        allow_empty=True,
    )

    def validate_answers(self, answers):
        for selected in answers.values():
            if len(selected) != len(set(selected)):
                raise serializers.ValidationError('Duplicate options are not allowed.')
        return answers


@api_view(['POST'])
@parser_classes([JSONParser])
@csrf_protect
def submit_exam(request, cert_id, exam):
    if _find_cert(cert_id) is None:
        return Response({'detail': 'Unknown certification.'}, status=status.HTTP_404_NOT_FOUND)

    questions = [_parse_question(q) for q in Question.objects.filter(
        certification=cert_id, exam=exam.upper())]
    if not questions:
        return Response({'detail': 'Exam not found.'}, status=status.HTTP_404_NOT_FOUND)

    serializer = ExamSubmissionSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    answers = serializer.validated_data['answers']
    questions_by_id = {str(q['id']): q for q in questions}
    if set(answers) - questions_by_id.keys():
        return Response({'answers': 'A question does not belong to this exam.'},
                        status=status.HTTP_400_BAD_REQUEST)

    for question_id, selected in answers.items():
        question = questions_by_id[question_id]
        options = {letter for letter, _ in question['options']}
        if not set(selected).issubset(options) or (not question['multiple'] and len(selected) > 1):
            return Response({'answers': f'Invalid options for question {question_id}.'},
                            status=status.HTTP_400_BAD_REQUEST)

    counts = {'correct': 0, 'wrong': 0, 'pending': 0, 'ungraded': 0}
    results = []
    earned = max_points = 0
    for question in questions:
        selected = answers.get(str(question['id']), [])
        correct = [option.strip() for option in (question['correct_option'] or '').split(',')
                   if option.strip()]
        if not selected:
            result = 'pending'
        elif not correct:
            result = 'ungraded'
        elif set(selected) == set(correct):
            result = 'correct'
        else:
            result = 'wrong'
        counts[result] += 1
        if correct:
            max_points += question['points']
            if result == 'correct':
                earned += question['points']
        results.append({
            'id': question['id'],
            'status': result,
            'correct_options': correct,
            'explanation_html': str(format_roman_numerals(question['answer'])),
        })

    structure = ExamStructure.objects.filter(certification=cert_id).first()
    pass_ratio = structure.passing_score / structure.total_points if structure else 0.65
    return Response({
        **counts,
        'earned_points': earned,
        'max_points': max_points,
        'status': 'Passed' if max_points and earned / max_points >= pass_ratio else 'Failed',
        'questions': results,
    })
