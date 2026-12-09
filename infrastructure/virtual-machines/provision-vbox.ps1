# Creates isolated Host-Only VirtualBox VM shells for IdentityForge (DC01, IAM01, PAM01, MON01, ASSET01).
# Does NOT delete or alter existing VMs. Attach an Ubuntu Server 24.04 LTS ISO before powering on.
param(
    [switch]$DryRun = $true,
    [string]$UbuntuIsoPath = "$env:USERPROFILE\Downloads\ubuntu-24.04-live-server-amd64.iso"
)

$ErrorActionPreference = "Stop"
$VBoxManage = "C:\Program Files\Oracle\VirtualBox\VBoxManage.exe"
if (-not (Test-Path $VBoxManage)) {
    throw "VBoxManage not found at $VBoxManage"
}

$Vms = @(
    @{ Name = "IdentityForge-DC01";    Cpu = 2; RamMb = 2048;  DiskMb = 20480 },
    @{ Name = "IdentityForge-IAM01";   Cpu = 4; RamMb = 10240; DiskMb = 81920 },
    @{ Name = "IdentityForge-PAM01";   Cpu = 4; RamMb = 6144;  DiskMb = 61440 },
    @{ Name = "IdentityForge-MON01";   Cpu = 4; RamMb = 8192;  DiskMb = 81920 },
    @{ Name = "IdentityForge-ASSET01"; Cpu = 2; RamMb = 2048;  DiskMb = 30720 }
)

$Existing = & $VBoxManage list vms
foreach ($vm in $Vms) {
    if ($Existing -match $vm.Name) {
        Write-Host "[SKIP] $($vm.Name) already exists."
        continue
    }
    $Cmds = @(
        "createvm --name $($vm.Name) --ostype Ubuntu_64 --register",
        "modifyvm $($vm.Name) --cpus $($vm.Cpu) --memory $($vm.RamMb) --nic1 nat --nic2 hostonly",
        "createmedium disk --filename `"$env:USERPROFILE\VirtualBox VMs\$($vm.Name)\$($vm.Name).vdi`" --size $($vm.DiskMb) --format VDI",
        "storagectl $($vm.Name) --name `"SATA`" --add sata --controller IntelAhci",
        "storageattach $($vm.Name) --storagectl `"SATA`" --port 0 --device 0 --type hdd --medium `"$env:USERPROFILE\VirtualBox VMs\$($vm.Name)\$($vm.Name).vdi`""
    )
    if ($DryRun) {
        Write-Host "[DRY-RUN] $($vm.Name):"
        $Cmds | ForEach-Object { Write-Host "  VBoxManage $_" }
    } else {
        foreach ($c in $Cmds) {
            Invoke-Expression "& `"$VBoxManage`" $c"
        }
        if (Test-Path $UbuntuIsoPath) {
            & $VBoxManage storageattach $vm.Name --storagectl "SATA" --port 1 --device 0 --type dvddrive --medium $UbuntuIsoPath
        }
    }
}
