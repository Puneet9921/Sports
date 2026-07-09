from django.db import models
from datetime import timedelta

# Teams
class Team(models.Model):
    name = models.CharField(max_length=100)
    logo = models.ImageField(upload_to='team_logos/', null=True, blank=True)

    def __str__(self):
        return self.name

# Players
class Player(models.Model):
    name = models.CharField(max_length=100)
    team = models.ForeignKey(Team, on_delete=models.CASCADE)
    role = models.CharField(max_length=50)  # e.g. Batsman, Bowler

    def __str__(self):
        return self.name
class TournamentRound(models.Model):
    tournament = models.ForeignKey('Tournament', on_delete=models.CASCADE, related_name='rounds')
    round_number = models.PositiveIntegerField()
    name = models.CharField(max_length=100)

    class Meta:
        ordering = ['round_number']


    def __str__(self):
        return f"{self.name} (Round {self.round_number})"
# Tournament
class Tournament(models.Model):
    FORMAT_CHOICES = (
        ('League', 'League'),
        ('Knockout', 'Knockout'),
        ('Mixed', 'Mixed'),
    )
    name = models.CharField(max_length=100)
    format = models.CharField(max_length=50, choices=FORMAT_CHOICES)  # League / Knockout
    start_date = models.DateField()
    winner = models.ForeignKey(Team, on_delete=models.SET_NULL, null=True, blank=True, related_name='won_tournaments')
    runner_up = models.ForeignKey(Team, on_delete=models.SET_NULL, null=True, blank=True, related_name='runnerup_tournaments')
    # models.py (update Tournament model)
    teams = models.ManyToManyField('Team', related_name='tournaments')


    def __str__(self):
        return self.name

    def assign_winner_and_runnerup(self):
        final_match = Match.objects.filter(tournament=self).order_by('-round').first()
        if final_match and final_match.winner:
            self.winner = final_match.winner
            self.runner_up = final_match.team1 if final_match.winner != final_match.team1 else final_match.team2
            self.save()
            return f"🏆 {self.winner.name} is Winner | 🥈 {self.runner_up.name} is Runner-Up"
        return "Final match not played yet."


# Match rounds
ROUND_CHOICES = (
    (0, 'League Stage'),
    (1, 'Quarter Final'),
    (2, 'Semi Final'),
    (3, 'Final'),
)

MATCH_TYPE_CHOICES = (
    ('League', 'League'),
    ('Knockout', 'Knockout'),
)
# Match Model


# class Match(models.Model):
#     tournament = models.ForeignKey(Tournament, on_delete=models.CASCADE)
#     team1 = models.ForeignKey(Team, on_delete=models.CASCADE, related_name='team1_matches')
#     # models.py
#     team2 = models.ForeignKey(Team, on_delete=models.CASCADE, null=True, blank=True)

    
#     winner = models.ForeignKey(Team, on_delete=models.SET_NULL, null=True, blank=True, related_name='match_wins')
#     date = models.DateTimeField()
#     ground = models.CharField(max_length=100)
#     match_type = models.CharField(max_length=20, choices=MATCH_TYPE_CHOICES, default='League')
#     round = models.IntegerField(choices=ROUND_CHOICES, default=0)
#     team1_points = models.IntegerField(default=0)
#     team2_points = models.IntegerField(default=0)
#     team1_score = models.CharField(max_length=50, blank=True, null=True)
#     team2_score = models.CharField(max_length=50, blank=True, null=True)
#     previous_match1 = models.ForeignKey('self', null=True, blank=True, on_delete=models.SET_NULL, related_name='next_match1')
#     previous_match2 = models.ForeignKey('self', null=True, blank=True, on_delete=models.SET_NULL, related_name='next_match2')


#     def __str__(self):
#         return f"{self.team1.name} vs {self.team2.name} - {self.get_round_display()}"
# it is correct

# Match Model
class Match(models.Model):
    tournament = models.ForeignKey(Tournament, on_delete=models.CASCADE)
    team1 = models.ForeignKey(Team, on_delete=models.CASCADE, related_name='team1_matches')
    team2 = models.ForeignKey(Team, on_delete=models.CASCADE, null=True, blank=True)
    winner = models.ForeignKey(Team, on_delete=models.SET_NULL, null=True, blank=True, related_name='match_wins')
    date = models.DateTimeField()
    ground = models.CharField(max_length=100)
    match_type = models.CharField(max_length=20, choices=MATCH_TYPE_CHOICES, default='League')
    round = models.IntegerField(choices=ROUND_CHOICES, default=0)
    team1_points = models.IntegerField(default=0)
    team2_points = models.IntegerField(default=0)
    team1_score = models.CharField(max_length=50, blank=True, null=True)
    team2_score = models.CharField(max_length=50, blank=True, null=True)
    previous_match1 = models.ForeignKey('self', null=True, blank=True, on_delete=models.SET_NULL, related_name='next_match1')
    previous_match2 = models.ForeignKey('self', null=True, blank=True, on_delete=models.SET_NULL, related_name='next_match2')
    round = models.ForeignKey(
    'TournamentRound',
    null=True,
    blank=True,
    on_delete=models.SET_NULL,
    related_name='matches'
)

    def __str__(self):
        round_display = self.round.name if self.round else "Round"
        return f"{self.tournament.name}: {self.team1} vs {self.team2} ({round_display})"


    # models.py inside Match model
def save(self, *args, **kwargs):
    super().save(*args, **kwargs)

    # Only for knockout matches and when winner is set
    if self.match_type == 'Knockout' and self.winner:
        next_round = self.round + 1
        existing = Match.objects.filter(
            tournament=self.tournament, round=next_round
        ).count()

        # Create or update next round match
        if existing < (Match.objects.filter(tournament=self.tournament, round=self.round).count() // 2):
            # Promote to next match (simplified version, assumes correct match count)
            Match.objects.create(
                tournament=self.tournament,
                team1=self.winner,
                team2=None,  # will be filled once opponent wins
                date=self.date + timedelta(days=1),
                round=next_round,
                match_type='Knockout',
                ground=self.ground
            )

