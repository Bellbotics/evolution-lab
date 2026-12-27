require "rails"
require "action_controller/railtie"
require "net/http"
require "json"

class ClaimsApp < Rails::Application
  config.load_defaults 7.2
  config.api_only = true
  config.eager_load = false
  config.hosts.clear
  config.secret_key_base = "synthetic-test-only-" * 8
  config.logger = Logger.new($stdout)
  config.log_level = :warn
end

class ClaimsController < ActionController::API
  before_action :identify
  rescue_from StandardError do
    render json: {error: "unavailable"}, status: 503
  end

  def index
    page = params.fetch(:page, "1")
    return render json: {error: "bad page"}, status: 400 unless page.match?(/\A[1-9]\z/)
    all = rows(@owner)
    render json: {claims: all.slice((page.to_i-1)*4, 4) || [], total: all.length, page: page.to_i}
  end

  def show
    id = params[:id]
    item = fetch_row("item/#{@owner}/#{id}") if id.match?(/\AC[0-9]+\z/)
    return render json: {error: "not found"}, status: 404 unless item
    render json: item
  end

  def receipt
    key = request.headers["Idempotency-Key"].to_s
    return render json: {error: "key required"}, status: 400 unless key.match?(/\A[a-z0-9-]{1,40}\z/)
    render json: fetch_row("receipt/#{@owner}/#{key}")
  end

  private

  def identify
    token = request.authorization
    unless ["Bearer demo-a", "Bearer demo-b"].include?(token)
      return render json: {error: "unauthorized"}, status: 401
    end
    @owner = token[-1]
  end

  # BEGIN PLAN
  def rows(owner)
    fetch_row("ids/#{owner}").map { |id| fetch_row("item/#{owner}/#{id}") }
  end
  # END PLAN

  def fetch_row(path)
    response = Net::HTTP.start("127.0.0.1", 9091, open_timeout: 0.5, read_timeout: 0.8) do |http|
      http.get("/#{path}")
    end
    raise "downstream" unless response.code == "200"
    JSON.parse(response.body)
  end
end

ClaimsApp.initialize!
ClaimsApp.routes.draw do
  get "/v1/claims", to: "claims#index"
  get "/v1/claims/:id", to: "claims#show"
  post "/v1/receipts", to: "claims#receipt"
end
