require_relative 'directory'
['east', 'north', '30000', 'unknown'].each do |name|
  result = Directory.call({'PATH_INFO'=>"/status/#{name}"})
  expected = name == 'unknown' ? nil : name
  raise 'Incorrect region' unless JSON.parse(result.last.first)['region'] == expected
  raise 'Incorrect status' unless result.first == (expected ? 200 : 404)
end
