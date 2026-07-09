from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from django.db.models import Count
from datetime import timedelta
from collections import defaultdict

from .models import Tournament, Match, Team, Player
from django.shortcuts import render
from .models import Tournament

# -------------------- Authentication --------------------
def login_view(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user:
            login(request, user)
            return redirect('admin_dashboard')
        else:
            messages.error(request, 'Invalid username or password')
    return render(request, 'cricket/login.html')

def logout_view(request):
    logout(request)
    messages.success(request, "You have been logged out.")
    return redirect('login')


# -------------------- Dashboard --------------------
@login_required
def admin_dashboard(request):
    total_teams = Team.objects.count()
    total_players = sum(team.player_set.count() for team in Team.objects.all())
    total_tournaments = Tournament.objects.count()
    total_matches = Match.objects.count()
    return render(request, 'cricket/admin_dashboard.html', {
        'total_teams': total_teams,
        'total_players': total_players,
        'total_tournaments': total_tournaments,
        'total_matches': total_matches,
    })


# -------------------- Tournament Views --------------------
def tournament_list(request):
    tournaments = Tournament.objects.all()
    return render(request, 'cricket/tournament_list.html', {'tournaments': tournaments})

def tournament_matches(request, tournament_id):
    tournament = get_object_or_404(Tournament, id=tournament_id)
    matches = Match.objects.filter(tournament=tournament).order_by('round', 'date')
    return render(request, 'cricket/tournament_matches.html', {
        'tournament': tournament,
        'matches': matches
    })

def tournament_bracket(request, tournament_id):
    tournament = get_object_or_404(Tournament, id=tournament_id)
    matches = Match.objects.filter(tournament=tournament).order_by('round')

    rounds = defaultdict(list)
    for match in matches:
        rounds[match.round].append(match)

    return render(request, 'cricket/tournament_bracket.html', {
        'tournament': tournament,
        'rounds': dict(sorted(rounds.items()))
    })

def tournament_detail(request, pk):
    tournament = get_object_or_404(Tournament, pk=pk)
    matches = Match.objects.filter(tournament=tournament).order_by('round', 'date')

    rounds = defaultdict(list)
    for match in matches:
        rounds[match.round].append(match)

    sorted_rounds = dict(sorted(rounds.items()))
    all_teams = tournament.teams.all()

    return render(request, 'cricket/tournament_detail.html', {
        'tournament': tournament,
        'rounds': sorted_rounds,
        'all_teams': all_teams,
    })

def assign_tournament_result(request, tournament_id):
    tournament = get_object_or_404(Tournament, id=tournament_id)
    result = tournament.assign_winner_and_runnerup()
    messages.success(request, result)
    return redirect('tournament_matches', tournament_id=tournament.id)


# -------------------- Team & Player Views --------------------
def team_list(request):
    teams = Team.objects.annotate(player_count=Count('player'))
    return render(request, 'cricket/team_list.html', {'teams': teams})

def player_list(request):
    players_by_team = {}
    teams = Team.objects.all().prefetch_related('player_set')
    for team in teams:
        players_by_team[team] = team.player_set.all()

    return render(request, 'cricket/player_list.html', {
        'players_by_team': players_by_team
    })


# -------------------- Match Views --------------------
def match_schedule(request):
    matches = Match.objects.select_related('team1', 'team2', 'tournament').order_by('date')
    return render(request, 'cricket/match_schedule.html', {'matches': matches})

def match_list(request):
    upcoming_matches = Match.objects.filter(date__gte=timezone.now()).order_by('date')
    return render(request, 'cricket/match_list.html', {'matches': upcoming_matches})

def match_map(request):
    matches = Match.objects.filter(date__gte=timezone.now())
    return render(request, 'cricket/match_map.html', {'matches': matches})

def set_match_winner(request, match_id, team_id):
    match = get_object_or_404(Match, id=match_id)
    winner = get_object_or_404(Team, id=team_id)
    match.winner = winner
    match.save()
    messages.success(request, f"Winner set: {winner.name}")
    return redirect('tournament_matches', tournament_id=match.tournament.id)


# -------------------- Generate Next Match (Optional) --------------------
def generate_next_match(request, match_id):
    match = get_object_or_404(Match, id=match_id)
    previous_match1 = match.previous_match1
    previous_match2 = match.previous_match2

    team1 = previous_match1.winner if previous_match1 and previous_match1.winner else None
    team2 = previous_match2.winner if previous_match2 and previous_match2.winner else None

    if team1 or team2:
        Match.objects.create(
            tournament=match.tournament,
            team1=team1,
            team2=team2,
            round=match.round + 1,
            date=match.date + timedelta(days=1),
            ground='To be decided',
            match_type='Knockout',
            previous_match1=previous_match1,
            previous_match2=previous_match2,
        )
    else:
        messages.warning(request, "No team qualified yet.")


from collections import defaultdict
from .models import Tournament, Match

def tournament_detail(request, tournament_id):
    tournament = get_object_or_404(Tournament, id=tournament_id)
    matches = Match.objects.filter(tournament=tournament).order_by('round', 'date')

    # Group matches by round
    rounds = defaultdict(list)
    for match in matches:
        rounds[match.round].append(match)

    return render(request, 'cricket/tournament_detail.html', {
        'tournament': tournament,
        'rounds': dict(rounds),  # Convert to regular dict for template
    })


def home(request):
    tournaments = Tournament.objects.all().order_by('-start_date')
    return render(request, 'cricket/home.html', {'tournaments': tournaments})
