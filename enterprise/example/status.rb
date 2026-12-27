require 'json'
class Status
  def self.call(env)
    sleep 0.035
    [200, {'content-type'=>'application/json'}, [JSON.generate('region'=>env['PATH_INFO'].split('/').last)]]
  end
end
