require 'json'

# Synthetic search over an in-memory directory. Entries have unique keys.
class Directory
  REGIONS = (['east', 'north', 'west'] + (1..30000).map(&:to_s)).freeze
  def self.call(env)
    name = env.fetch('PATH_INFO').split('/').last
    match = REGIONS.select { |region| region == name }.first
    [match ? 200 : 404, {'content-type' => 'application/json'}, [JSON.generate('region' => match)]]
  end
end
