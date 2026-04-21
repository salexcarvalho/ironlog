export interface OpsInsights {
  generated_at: string
  consultations: {
    total: number
    status_funnel: Record<string, number>
    sla: {
      threshold_hours: number
      avg_response_hours: number | null
      within_sla_rate: number | null
      pending_responses: number
      breached: number
      responded_count: number
    }
  }
  marketplace: {
    active_profiles: number
    price: {
      average_brl: number | null
      min_brl: number | null
      max_brl: number | null
    }
    state_distribution: Record<string, number>
    rating: {
      weighted_avg: number
      total_count: number
      evolution: Array<{
        month: string
        profiles: number
        rating_avg: number
        rating_count: number
      }>
    }
  }
  referrals: {
    pipeline: {
      generated: number
      claimed: number
      completed: number
    }
    reward_days: {
      total: number
      average_per_completed: number
    }
  }
  social_ops: {
    leaderboard_snapshots: {
      total: number
      weekly_last_generated_at: string | null
      monthly_last_generated_at: string | null
    }
    moderation: {
      total_reports: number
      status: Record<string, number>
      avg_resolution_hours: number | null
    }
  }
  compliance_ops: {
    privacy_requests: {
      total: number
      pending: number
      processing: number
      overdue: number
      completed: number
      inbox: Array<{
        id: string
        request_type: string
        status: string
        sla_due_at: string
        created_at: string
        is_overdue: boolean
      }>
    }
    audit: {
      total_recent: number
      last_24h: number
    }
  }
  data_quality: {
    coverage_cards: {
      total_gyms: number
      gyms_without_settings: number
      gyms_without_xp_rules: number
      gyms_without_achievements: number
    }
    current_tenant: {
      gym_id: string
      has_settings: boolean
      has_xp_rules: boolean
      has_achievements: boolean
    }
  }
}
