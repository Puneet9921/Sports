from django.urls import path
from webapp import views
urlpatterns = [
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('admin-dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('tournaments/', views.tournament_list, name='tournament_list'),
    path('tournament/<int:tournament_id>/matches/', views.tournament_matches, name='tournament_matches'),
    path('tournament/<int:tournament_id>/bracket/', views.tournament_bracket, name='tournament_bracket'),
    path('match/<int:match_id>/set-winner/<int:team_id>/', views.set_match_winner, name='set_match_winner'),
    path('tournament/<int:tournament_id>/assign-result/', views.assign_tournament_result, name='assign_tournament_result'),
    path('team_list/', views.team_list, name='team_list'),
    path('players/', views.player_list, name='player_list'),
    path('schedule/', views.match_schedule, name='match_schedule'),
    path('map/', views.match_map, name='map'),
    path('tournament/<int:tournament_id>/', views.tournament_detail, name='tournament_detail'),
    path('matches/', views.match_list, name='match_list'),
    path('', views.home, name='home'),
]
