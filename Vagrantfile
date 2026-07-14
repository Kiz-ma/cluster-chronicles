Vagrant.configure("2") do |config|

    if Vagrant.has_plugin?("vagrant-vbguest")
        config.vbguest.auto_update = false
    end

    # Place new private ssh key into each VM
    config.ssh.insert_key = true
    config.vm.boot_timeout = 600

    # Global defaults
    config.vm.provider "virtualbox" do |vb|
        vb.memory = 1024
        vb.cpus = 2
    end

    # Define the Load Balancer
    config.vm.define "lb01" do |lb|
        lb.vm.hostname = "lb01"
        lb.vm.box = "bento/ubuntu-24.04"
        lb.vm.network "private_network", ip: "192.168.56.10"
        lb.vm.provision "ansible_local" do |ansible|
            ansible.playbook = "ansible/playbook.yml"
        end
    end

    # Define the Web Servers
    config.vm.define "web01" do |web|
        web.vm.hostname = "web01"
        web.vm.box = "bento/ubuntu-24.04"
        web.vm.network "private_network", ip: "192.168.56.11"
        web.vm.provision "ansible_local" do |ansible|
            ansible.playbook = "ansible/playbook.yml"
        end
    end

    config.vm.define "web02" do |web|
        web.vm.hostname = "web02"
        web.vm.box = "bento/ubuntu-24.04"
        web.vm.network "private_network", ip: "192.168.56.12"
        web.vm.provision "ansible_local" do |ansible|
            ansible.playbook = "ansible/playbook.yml"
        end
    end

    # Define the App Server
    config.vm.define "app01" do |app|
        app.vm.hostname = "app01"
        app.vm.box = "bento/ubuntu-24.04"
        app.vm.network "private_network", ip: "192.168.56.13"
        app.vm.provision "ansible_local" do |ansible|
            ansible.playbook = "ansible/playbook.yml"
        end
    end

    # Define the Backup Server
    config.vm.define "backup01" do |backup|
        backup.vm.hostname = "backup01"
        backup.vm.box = "bento/ubuntu-24.04"
        backup.vm.network "private_network", ip: "192.168.56.14"
        backup.vm.provision "ansible_local" do |ansible|
            ansible.playbook = "ansible/playbook.yml"
        end
    end

    # Define the Continuous Integration Server
    config.vm.define "ci01" do |ci|
        ci.vm.hostname = "ci01"
        ci.vm.box = "bento/ubuntu-24.04"
        ci.vm.network "private_network", ip: "192.168.56.15"

        ci.vm.provider "virtualbox" do |vb|
            vb.memory = 2048
        end

        ci.vm.provision "ansible_local" do |ansible|
            ansible.playbook = "ansible/playbook.yml"
        end
    end

    # Define the Monitoring and Logging Server
    config.vm.define "mon01" do |mon|
        mon.vm.hostname = "mon01"
        mon.vm.box = "bento/ubuntu-24.04"
        mon.vm.network "private_network", ip: "192.168.56.16"

        mon.vm.provider "virtualbox" do |vb|
            vb.memory = 6000
            vb.cpus = 2
        end

        mon.vm.provision "ansible_local" do |ansible|
            ansible.playbook = "ansible/playbook.yml"
        end
    end
end