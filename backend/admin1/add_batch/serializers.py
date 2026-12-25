from rest_framework import serializers

from .models import Batch


class BatchSerializer(serializers.ModelSerializer):
    students = serializers.SerializerMethodField()

    class Meta:
        model = Batch
        fields = ["id", "name", "franchise", "students", "start", "end", "status"]
        read_only_fields = ["id", "students"]

    def get_students(self, obj):
        return obj.student_records.count()

    def validate(self, attrs):
        start = attrs.get("start", getattr(self.instance, "start", None))
        end = attrs.get("end", getattr(self.instance, "end", None))
        if start and end and end < start:
            raise serializers.ValidationError(
                {"end": "Batch end date cannot be earlier than the start date."}
            )
        return attrs
