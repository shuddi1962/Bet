"""Initial migration - Create all tables

Revision ID: 001_initial
Revises:
Create Date: 2026-08-29

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = '001_initial'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Data Sources
    op.create_table('data_sources',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=200), nullable=False),
        sa.Column('type', sa.String(length=50), nullable=False),
        sa.Column('base_url', sa.String(length=500), nullable=True),
        sa.Column('access_type', sa.Enum('open_dataset', 'public_api', 'free_api', 'paid_api', 'licensed_feed', 'permitted_web', 'restricted_web', 'unknown', name='accesstype'), nullable=True),
        sa.Column('license_status', sa.Enum('open', 'cc0', 'cc_by', 'research_only', 'personal_use', 'commercial_allowed', 'requires_license', 'unknown', name='licensestatus'), nullable=True),
        sa.Column('automation_status', sa.Enum('enabled', 'disabled', 'ready', 'blocked', 'not_tested', name='automationstatus'), nullable=True),
        sa.Column('rate_limit', sa.String(length=100), nullable=True),
        sa.Column('coverage', sa.Text(), nullable=True),
        sa.Column('historical_coverage', sa.Text(), nullable=True),
        sa.Column('commercial_use', sa.Boolean(), nullable=True),
        sa.Column('redistribution_allowed', sa.Boolean(), nullable=True),
        sa.Column('enabled', sa.Boolean(), nullable=True),
        sa.Column('priority', sa.Integer(), nullable=True),
        sa.Column('last_success', sa.DateTime(timezone=True), nullable=True),
        sa.Column('last_failure', sa.DateTime(timezone=True), nullable=True),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('name')
    )
    op.create_index(op.f('ix_data_sources_id'), 'data_sources', ['id'], unique=False)

    # Teams
    op.create_table('teams',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('canonical_name', sa.String(length=200), nullable=False),
        sa.Column('short_name', sa.String(length=50), nullable=False),
        sa.Column('country', sa.String(length=100), nullable=False),
        sa.Column('city', sa.String(length=100), nullable=True),
        sa.Column('logo_url', sa.String(length=500), nullable=True),
        sa.Column('founded_year', sa.Integer(), nullable=True),
        sa.Column('active', sa.Boolean(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_teams_canonical_name'), 'teams', ['canonical_name'], unique=False)
    op.create_index(op.f('ix_teams_country'), 'teams', ['country'], unique=False)
    op.create_index(op.f('ix_teams_id'), 'teams', ['id'], unique=False)

    # Team Aliases
    op.create_table('team_aliases',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('team_id', sa.Integer(), nullable=False),
        sa.Column('alias', sa.String(length=200), nullable=False),
        sa.Column('source_id', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['source_id'], ['data_sources.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['team_id'], ['teams.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_team_aliases_alias'), 'team_aliases', ['alias'], unique=False)
    op.create_index(op.f('ix_team_aliases_id'), 'team_aliases', ['id'], unique=False)

    # Competitions
    op.create_table('competitions',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=200), nullable=False),
        sa.Column('short_name', sa.String(length=50), nullable=False),
        sa.Column('country', sa.String(length=100), nullable=False),
        sa.Column('tier', sa.Enum('tier_1', 'tier_2', 'tier_3', 'tier_4', name='competitiontier'), nullable=True),
        sa.Column('competition_type', sa.Enum('league', 'cup', 'international', 'friendly', name='competitiontype'), nullable=True),
        sa.Column('logo_url', sa.String(length=500), nullable=True),
        sa.Column('external_api_id', sa.String(length=200), nullable=True),
        sa.Column('active', sa.Boolean(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_competitions_country'), 'competitions', ['country'], unique=False)
    op.create_index(op.f('ix_competitions_id'), 'competitions', ['id'], unique=False)
    op.create_index(op.f('ix_competitions_name'), 'competitions', ['name'], unique=False)

    # Competition Aliases
    op.create_table('competition_aliases',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('competition_id', sa.Integer(), nullable=False),
        sa.Column('alias', sa.String(length=200), nullable=False),
        sa.Column('source_id', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['competition_id'], ['competitions.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['source_id'], ['data_sources.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_competition_aliases_alias'), 'competition_aliases', ['alias'], unique=False)
    op.create_index(op.f('ix_competition_aliases_id'), 'competition_aliases', ['id'], unique=False)

    # Seasons
    op.create_table('seasons',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('competition_id', sa.Integer(), nullable=False),
        sa.Column('year', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('start_date', sa.String(length=10), nullable=True),
        sa.Column('end_date', sa.String(length=10), nullable=True),
        sa.Column('current', sa.Boolean(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['competition_id'], ['competitions.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_seasons_id'), 'seasons', ['id'], unique=False)

    # Fixtures
    op.create_table('fixtures',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('competition_id', sa.Integer(), nullable=False),
        sa.Column('season_id', sa.Integer(), nullable=True),
        sa.Column('home_team_id', sa.Integer(), nullable=False),
        sa.Column('away_team_id', sa.Integer(), nullable=False),
        sa.Column('scheduled_kickoff_utc', sa.DateTime(timezone=True), nullable=False),
        sa.Column('venue_id', sa.Integer(), nullable=True),
        sa.Column('status', sa.Enum('discovered', 'confirmed', 'data_collection', 'prematch', 'lineup_pending', 'final_prematch', 'live', 'finished', 'settled', 'evaluated', 'postponed', 'cancelled', 'abandoned', 'suspended', name='fxstatus'), nullable=True),
        sa.Column('matchday', sa.Integer(), nullable=True),
        sa.Column('round', sa.String(length=100), nullable=True),
        sa.Column('stage', sa.String(length=100), nullable=True),
        sa.Column('source_confidence', sa.Float(), nullable=True),
        sa.Column('needs_review', sa.Boolean(), nullable=True),
        sa.Column('review_notes', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['away_team_id'], ['teams.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['competition_id'], ['competitions.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['home_team_id'], ['teams.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['season_id'], ['seasons.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_fixtures_id'), 'fixtures', ['id'], unique=False)
    op.create_index(op.f('ix_fixtures_scheduled_kickoff_utc'), 'fixtures', ['scheduled_kickoff_utc'], unique=False)

    # Fixture Sources
    op.create_table('fixture_sources',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('fixture_id', sa.Integer(), nullable=False),
        sa.Column('source_id', sa.Integer(), nullable=False),
        sa.Column('external_id', sa.String(length=200), nullable=False),
        sa.Column('external_url', sa.String(length=500), nullable=True),
        sa.Column('data_payload', sa.Text(), nullable=True),
        sa.Column('last_verified', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['fixture_id'], ['fixtures.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['source_id'], ['data_sources.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_fixture_sources_id'), 'fixture_sources', ['id'], unique=False)

    # Match Results
    op.create_table('match_results',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('fixture_id', sa.Integer(), nullable=False),
        sa.Column('home_goals', sa.Integer(), nullable=True),
        sa.Column('away_goals', sa.Integer(), nullable=True),
        sa.Column('home_xg', sa.Float(), nullable=True),
        sa.Column('away_xg', sa.Float(), nullable=True),
        sa.Column('home_shots', sa.Integer(), nullable=True),
        sa.Column('away_shots', sa.Integer(), nullable=True),
        sa.Column('home_shots_on_target', sa.Integer(), nullable=True),
        sa.Column('away_shots_on_target', sa.Integer(), nullable=True),
        sa.Column('home_corners', sa.Integer(), nullable=True),
        sa.Column('away_corners', sa.Integer(), nullable=True),
        sa.Column('home_cards', sa.Integer(), nullable=True),
        sa.Column('away_cards', sa.Integer(), nullable=True),
        sa.Column('home_fouls', sa.Integer(), nullable=True),
        sa.Column('away_fouls', sa.Integer(), nullable=True),
        sa.Column('home_possession', sa.Float(), nullable=True),
        sa.Column('away_possession', sa.Float(), nullable=True),
        sa.Column('referee', sa.String(length=200), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['fixture_id'], ['fixtures.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('fixture_id')
    )
    op.create_index(op.f('ix_match_results_id'), 'match_results', ['id'], unique=False)

    # Match Events
    op.create_table('match_events',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('match_result_id', sa.Integer(), nullable=False),
        sa.Column('event_type', sa.String(length=50), nullable=False),
        sa.Column('minute', sa.Integer(), nullable=True),
        sa.Column('player', sa.String(length=200), nullable=True),
        sa.Column('team', sa.String(length=200), nullable=True),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['match_result_id'], ['match_results.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_match_events_id'), 'match_events', ['id'], unique=False)

    # Predictions
    op.create_table('predictions',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('fixture_id', sa.Integer(), nullable=False),
        sa.Column('market', sa.Enum('match_winner', 'draw_no_bet', 'btts', 'over_goals', 'under_goals', 'asian_handicap', 'corners', 'cards', 'shots', 'shots_on_target', 'fouls', 'correct_score', name='markettype'), nullable=False),
        sa.Column('selection', sa.String(length=200), nullable=False),
        sa.Column('raw_probability', sa.Float(), nullable=False),
        sa.Column('calibrated_probability', sa.Float(), nullable=False),
        sa.Column('fair_odds', sa.Float(), nullable=False),
        sa.Column('confidence', sa.Enum('very_low', 'low', 'medium', 'high', 'very_high', name='confidencelevel'), nullable=True),
        sa.Column('data_quality', sa.Enum('insufficient', 'd', 'c', 'b', 'a', 'a_plus', name='dataquality'), nullable=True),
        sa.Column('model_version', sa.String(length=50), nullable=True),
        sa.Column('feature_version', sa.String(length=50), nullable=True),
        sa.Column('source_id', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['fixture_id'], ['fixtures.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['source_id'], ['data_sources.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_predictions_id'), 'predictions', ['id'], unique=False)

    # Prediction Locks
    op.create_table('prediction_locks',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('prediction_id', sa.Integer(), nullable=False),
        sa.Column('locked_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('locked_by', sa.String(length=100), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['prediction_id'], ['predictions.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_prediction_locks_id'), 'prediction_locks', ['id'], unique=False)


def downgrade() -> None:
    op.drop_table('prediction_locks')
    op.drop_index(op.f('ix_predictions_id'), table_name='predictions')
    op.drop_table('predictions')
    op.drop_index(op.f('ix_match_events_id'), table_name='match_events')
    op.drop_table('match_events')
    op.drop_index(op.f('ix_match_results_id'), table_name='match_results')
    op.drop_table('match_results')
    op.drop_index(op.f('ix_fixture_sources_id'), table_name='fixture_sources')
    op.drop_table('fixture_sources')
    op.drop_index(op.f('ix_fixtures_scheduled_kickoff_utc'), table_name='fixtures')
    op.drop_index(op.f('ix_fixtures_id'), table_name='fixtures')
    op.drop_index(op.f('ix_seasons_id'), table_name='seasons')
    op.drop_index(op.f('ix_competition_aliases_id'), table_name='competition_aliases')
    op.drop_index(op.f('ix_competition_aliases_alias'), table_name='competition_aliases')
    op.drop_table('competition_aliases')
    op.drop_index(op.f('ix_competitions_name'), table_name='competitions')
    op.drop_index(op.f('ix_competitions_id'), table_name='competitions')
    op.drop_index(op.f('ix_competitions_country'), table_name='competitions')
    op.drop_table('competitions')
    op.drop_index(op.f('ix_team_aliases_id'), table_name='team_aliases')
    op.drop_index(op.f('ix_team_aliases_alias'), table_name='team_aliases')
    op.drop_table('team_aliases')
    op.drop_index(op.f('ix_teams_id'), table_name='teams')
    op.drop_index(op.f('ix_teams_country'), table_name='teams')
    op.drop_index(op.f('ix_teams_canonical_name'), table_name='teams')
    op.drop_table('teams')
    op.drop_index(op.f('ix_data_sources_id'), table_name='data_sources')
    op.drop_table('data_sources')
    op.execute('DROP TYPE IF EXISTS accesstype')
    op.execute('DROP TYPE IF EXISTS licensestatus')
    op.execute('DROP TYPE IF EXISTS automationstatus')
    op.execute('DROP TYPE IF EXISTS competitiontier')
    op.execute('DROP TYPE IF EXISTS competitiontype')
    op.execute('DROP TYPE IF EXISTS fxstatus')
    op.execute('DROP TYPE IF EXISTS markettype')
    op.execute('DROP TYPE IF EXISTS confidencelevel')
    op.execute('DROP TYPE IF EXISTS dataquality')
