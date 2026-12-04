from rest_framework import serializers
from .models import Opportunity, UserSavedOpportunity, UserApplication, OpportunityMatch, OpportunitySource


class OpportunitySerializer(serializers.ModelSerializer):
    registration_status = serializers.SerializerMethodField()

    class Meta:
        model = Opportunity
        fields = [
            "id", "title", "organizer", "short_desc", "description",
            "category", "subcategory", "tags", "required_skills", "preferred_skills",
            "eligibility_text", "eligible_degrees", "eligible_years", "eligible_locations",
            "mode", "location", "is_paid", "stipend", "prize_details",
            "registration_open_date", "registration_deadline",
            "event_start_date", "event_end_date",
            "official_registration_url", "original_source_url",
            "source_name", "verification_status", "registration_status",
            "is_featured", "discovered_at",
        ]

    def get_registration_status(self, obj):
        return obj.compute_registration_status()


class OpportunityMatchSerializer(serializers.ModelSerializer):
    opportunity = OpportunitySerializer(read_only=True)

    class Meta:
        model = OpportunityMatch
        fields = [
            "id", "opportunity",
            "total_score", "skill_score", "interest_score",
            "eligibility_score", "career_score", "growth_score", "location_score",
            "matched_skills", "matched_interests", "match_reasons", "is_growth_match",
            "computed_at",
        ]


class UserSavedOpportunitySerializer(serializers.ModelSerializer):
    opportunity = OpportunitySerializer(read_only=True)

    class Meta:
        model  = UserSavedOpportunity
        fields = ["id", "opportunity", "saved_at", "notes"]


class UserApplicationSerializer(serializers.ModelSerializer):
    opportunity = OpportunitySerializer(read_only=True)

    class Meta:
        model  = UserApplication
        fields = [
            "id", "opportunity", "status", "notes",
            "checklist", "applied_at", "created_at", "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]


class OpportunitySourceSerializer(serializers.ModelSerializer):
    class Meta:
        model  = OpportunitySource
        fields = [
            "id", "name", "display_name", "source_type", "base_url",
            "status", "fetch_interval_hours",
            "last_fetched_at", "last_success_at",
            "consecutive_errors", "total_fetched", "last_error_message",
        ]
