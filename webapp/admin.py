from django.contrib import admin, messages
from django.utils import timezone
from django.db.models import Max
from django import forms
from datetime import timedelta
import random

from .models import Team, Player, Tournament, Match, TournamentRound

# -------------------------- Constants ---------------------------
GROUNDS = ['M. Chinnaswamy Stadium', 'Eden Gardens', 'Wankhede', 'Chepauk', 'Feroz Shah Kotla']

# -------------------------- Custom Admin Form ---------------------------
class TournamentAdminForm(forms.ModelForm):
    number_of_rounds = forms.IntegerField(required=False, label="Number of Rounds (only on create)")

    class Meta:
        model = Tournament
        fields = '__all__'

# -------------------------- Inline Admins ---------------------------
class UpcomingMatchInline(admin.TabularInline):
    model = Match
    extra = 0
    fields = ('team1', 'team2', 'date', 'ground', 'round', 'winner')
    readonly_fields = fields

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.filter(date__gte=timezone.now()).order_by('date')

class TournamentRoundInline(admin.TabularInline):
    model = TournamentRound
    extra = 0

# -------------------------- Match Generator ---------------------------
def generate_tournament_matches(tournament):
    teams = list(tournament.teams.all())
    random.shuffle(teams)

    if len(teams) < 2:
        return 0

    match_date = tournament.start_date or timezone.now().date()
    matches = []

    if tournament.format == 'League':
        total_teams = len(teams)
        league_rounds = 2 if total_teams > 24 else 1
        teams_per_group = total_teams // league_rounds

        for round_num in range(league_rounds):
            group_teams = teams[round_num * teams_per_group : (round_num + 1) * teams_per_group]
            for i in range(len(group_teams)):
                for j in range(i + 1, len(group_teams)):
                    matches.append(Match(
                        tournament=tournament,
                        team1=group_teams[i],
                        team2=group_teams[j],
                        date=match_date,
                        ground=random.choice(GROUNDS),
                        match_type='League',
                        round=None
                    ))
                    match_date += timedelta(days=1)

        Match.objects.bulk_create(matches)

    elif tournament.format == 'Knockout':
        round_number = 1
        bye_team = None

        if len(teams) % 2 != 0:
            bye_team = teams.pop()

        round_obj, _ = TournamentRound.objects.get_or_create(
            tournament=tournament,
            round_number=round_number,
            defaults={'name': f"Round {round_number}"}
        )

        for i in range(0, len(teams), 2):
            matches.append(Match(
                tournament=tournament,
                team1=teams[i],
                team2=teams[i + 1],
                date=match_date,
                ground=random.choice(GROUNDS),
                match_type='Knockout',
                round=round_obj
            ))
            match_date += timedelta(days=1)

        Match.objects.bulk_create(matches)

        if bye_team:
            Match.objects.create(
                tournament=tournament,
                team1=bye_team,
                team2=None,
                winner=bye_team,
                date=match_date,
                ground="(Bye)",
                match_type='Knockout',
                round=round_obj
            )

    return len(matches)

# -------------------------- Admin Action: Generate Matches ---------------------------
@admin.action(description="Generate Matches")
def generate_matches(modeladmin, request, queryset):
    total = 0
    for tournament in queryset:
        Match.objects.filter(tournament=tournament).delete()
        count = generate_tournament_matches(tournament)
        total += count
    modeladmin.message_user(request, f"{total} matches generated across {queryset.count()} tournament(s).")

# -------------------------- Admin Action: Generate Next Knockout Round ---------------------------
@admin.action(description="Generate Next Knockout Round")
def generate_next_round(modeladmin, request, queryset):
    for tournament in queryset:
        matches = Match.objects.filter(tournament=tournament).order_by('round__round_number')
        if not matches.exists():
            messages.warning(request, f"{tournament.name}: No matches found.")
            continue

        latest_round = matches.aggregate(Max('round__round_number'))['round__round_number__max'] or 1
        current_matches = Match.objects.filter(tournament=tournament, round__round_number=latest_round, winner__isnull=False)
        winners = [m.winner for m in current_matches if m.winner]

        if len(current_matches) == 1 and len(winners) == 1:
            final_match = current_matches.first()
            tournament.winner = final_match.winner
            tournament.runner_up = final_match.team1 if final_match.winner == final_match.team2 else final_match.team2
            tournament.save()
            messages.success(request, f"{tournament.name}: Champion is {tournament.winner.name} 🏆")
            continue

        if len(winners) < 2:
            messages.warning(request, f"{tournament.name}: Not enough winners to generate next round.")
            continue

        random.shuffle(winners)
        next_round_number = latest_round + 1

        round_obj, _ = TournamentRound.objects.get_or_create(
            tournament=tournament,
            round_number=next_round_number,
            defaults={'name': f"Round {next_round_number}"}
        )

        match_date = timezone.now().date() + timedelta(days=1)
        next_matches = []
        bye_team = None

        if len(winners) % 2 != 0:
            bye_team = winners.pop()

        for i in range(0, len(winners), 2):
            next_matches.append(Match(
                tournament=tournament,
                team1=winners[i],
                team2=winners[i + 1],
                round=round_obj,
                date=match_date,
                ground=random.choice(GROUNDS),
                match_type='Knockout'
            ))
            match_date += timedelta(days=1)

        Match.objects.bulk_create(next_matches)

        if bye_team:
            Match.objects.create(
                tournament=tournament,
                team1=bye_team,
                team2=None,
                winner=bye_team,
                date=match_date,
                ground="(Bye)",
                match_type='Knockout',
                round=round_obj
            )

        messages.success(request, f"{tournament.name}: {round_obj.name} generated.")

# -------------------------- Tournament Admin ---------------------------
@admin.register(Tournament)
class TournamentAdmin(admin.ModelAdmin):
    form = TournamentAdminForm
    list_display = ('name', 'format', 'start_date', 'winner', 'runner_up')
    list_filter = ('format',)
    search_fields = ('name',)
    filter_horizontal = ['teams']
    actions = [generate_matches, generate_next_round]
    inlines = [UpcomingMatchInline, TournamentRoundInline]

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        if not change and form.cleaned_data.get('number_of_rounds'):
            num = form.cleaned_data['number_of_rounds']
            TournamentRound.objects.bulk_create([
                TournamentRound(tournament=obj, round_number=i+1, name=f"Round {i+1}")
                for i in range(num)
            ])

# -------------------------- Team Admin ---------------------------
@admin.register(Team)
class TeamAdmin(admin.ModelAdmin):
    list_display = ('name',)
    search_fields = ('name',)

# -------------------------- Player Admin ---------------------------
@admin.register(Player)
class PlayerAdmin(admin.ModelAdmin):
    list_display = ('name', 'team', 'role')
    list_filter = ('role', 'team')
    search_fields = ('name',)

# -------------------------- Match Admin ---------------------------
@admin.register(Match)
class MatchAdmin(admin.ModelAdmin):
    list_display = (
        'tournament', 'team1', 'team2', 'match_type', 'get_round_name',
        'date', 'ground', 'winner', 'team1_points', 'team2_points',
        'team1_score', 'team2_score'
    )
    list_editable = ('team1_score', 'team2_score')
    list_filter = ('match_type', 'round', 'tournament')
    search_fields = ('tournament__name', 'team1__name', 'team2__name', 'ground')
    date_hierarchy = 'date'

    def get_round_name(self, obj):
        return obj.round.name if obj.round else "-"
    get_round_name.short_description = 'Round'
