locals {
  observability_zone      = local.availability_zones[0]
  observability_address   = cidrhost(local.application_subnet_cidrs[local.observability_zone], 10)
  observability_namespace = "${local.name_prefix}.internal"
  observability_endpoint  = "http://${local.observability_address}:4318/v1/traces"
  observability_trace_environment = var.observability_enabled ? [{
    name  = "PORTFOLIO_RAG_TRACE_ENDPOINT"
    value = local.observability_endpoint
  }] : []
  observability_metrics_environment = var.observability_enabled ? [{
    name  = "PORTFOLIO_RAG_API_METRICS_ENABLED"
    value = "true"
  }] : []

  observability_directory = "${path.module}/../../docker/observability"
  observability_services = {
    for name in ["phoenix", "prometheus", "grafana"] :
    name => yamldecode(file("${path.module}/../../compose.yaml")).services[name]
  }
  observability_files = merge(
    {
      "/opt/portfolio-rag/compose.yaml" = yamlencode({
        name     = "portfolio-rag-observability"
        services = local.observability_services
        volumes  = { for name in keys(local.observability_services) : "${name}-data" => {} }
      })
      "/opt/portfolio-rag/compose.ec2.yaml" = file("${local.observability_directory}/compose.ec2.yaml")
      "/opt/portfolio-rag/docker/observability/grafana.ec2.ini" = file(
        "${local.observability_directory}/grafana.ec2.ini",
      )
      "/opt/portfolio-rag/docker/observability/prometheus.yml" = templatefile(
        "${path.module}/observability/prometheus.yml.tftpl",
        { api_hostname = "api.${local.observability_namespace}" },
      )
      "/etc/nginx/sites-available/portfolio-rag-observability"  = file("${path.module}/observability/otlp.conf")
      "/etc/systemd/system/docker.service.d/observability.conf" = file("${path.module}/observability/docker.conf")
      "/etc/systemd/system/portfolio-rag-observability.service" = file("${path.module}/observability/compose.service")
    },
    {
      for path in fileset(local.observability_directory, "grafana/**") :
      "/opt/portfolio-rag/docker/observability/${path}" => file("${local.observability_directory}/${path}")
    },
  )
}

data "aws_ami" "observability" {
  count       = var.observability_enabled ? 1 : 0
  most_recent = true
  owners      = ["099720109477"] # Canonical's Ubuntu publisher in commercial AWS.

  filter {
    name   = "name"
    values = ["ubuntu/images/hvm-ssd-gp3/ubuntu-noble-24.04-amd64-server-*"]
  }
}

resource "aws_instance" "observability" {
  count = var.observability_enabled ? 1 : 0

  ami                         = data.aws_ami.observability[0].id
  instance_type               = "t3.medium"
  subnet_id                   = aws_subnet.application[local.observability_zone].id
  private_ip                  = local.observability_address
  associate_public_ip_address = false
  vpc_security_group_ids      = [aws_security_group.observability[0].id]
  iam_instance_profile        = aws_iam_instance_profile.observability[0].name
  user_data_replace_on_change = true

  metadata_options {
    http_tokens                 = "required"
    http_put_response_hop_limit = 1
  }

  root_block_device {
    encrypted   = true
    volume_type = "gp3"
  }

  user_data_base64 = base64gzip("#cloud-config\n${yamlencode({
    write_files = concat(
      [for path, content in local.observability_files : { path = path, content = content }],
      [{
        path        = "/usr/local/sbin/mount-observability-data"
        permissions = "0755"
        content = templatefile("${path.module}/observability/mount-data.sh.tftpl", {
          volume_serial = replace(aws_ebs_volume.observability[0].id, "-", "")
        })
      }],
    )
    runcmd = [["bash", "-e", "-c", file("${path.module}/observability/bootstrap.sh")]]
  })}")

  tags = { Name = "${local.name_prefix}-observability" }

  # Updating the AMI is an explicit host replacement, independent of application deploys.
  lifecycle {
    ignore_changes = [ami]
  }

  depends_on = [
    aws_iam_role_policy_attachment.observability,
    aws_route_table_association.application,
    aws_vpc_security_group_egress_rule.observability_web,
  ]
}

resource "aws_ebs_volume" "observability" {
  count = var.observability_enabled ? 1 : 0

  availability_zone = local.observability_zone
  encrypted         = true
  size              = 20
  snapshot_id       = var.observability_snapshot_id
  type              = "gp3"

  tags = { Name = "${local.name_prefix}-observability-data" }

  lifecycle {
    # A restore snapshot is only used when creating the data volume.
    ignore_changes = [snapshot_id]
  }
}

resource "aws_volume_attachment" "observability" {
  count = var.observability_enabled ? 1 : 0

  device_name                    = "/dev/sdf"
  instance_id                    = aws_instance.observability[0].id
  volume_id                      = aws_ebs_volume.observability[0].id
  stop_instance_before_detaching = true
}

resource "aws_iam_role" "observability" {
  count = var.observability_enabled ? 1 : 0

  name = "${local.name_prefix}-observability-host"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Action    = "sts:AssumeRole"
      Principal = { Service = "ec2.amazonaws.com" }
    }]
  })
}

resource "aws_iam_role_policy_attachment" "observability" {
  count = var.observability_enabled ? 1 : 0

  role       = aws_iam_role.observability[0].name
  policy_arn = "arn:${data.aws_partition.current.partition}:iam::aws:policy/AmazonSSMManagedInstanceCore"
}

resource "aws_iam_instance_profile" "observability" {
  count = var.observability_enabled ? 1 : 0

  name = aws_iam_role.observability[0].name
  role = aws_iam_role.observability[0].name
}

resource "aws_service_discovery_private_dns_namespace" "observability" {
  count = var.observability_enabled ? 1 : 0

  name = local.observability_namespace
  vpc  = aws_vpc.main.id
}

resource "aws_service_discovery_service" "observability_api" {
  count = var.observability_enabled ? 1 : 0

  name = "api"

  dns_config {
    namespace_id   = aws_service_discovery_private_dns_namespace.observability[0].id
    routing_policy = "MULTIVALUE"

    dns_records {
      ttl  = 10
      type = "A"
    }
  }
}

resource "aws_security_group" "observability" {
  count = var.observability_enabled ? 1 : 0

  name        = "${local.name_prefix}-observability"
  description = "Private observability host with application-only OTLP ingress"
  vpc_id      = aws_vpc.main.id
}

resource "aws_vpc_security_group_egress_rule" "observability_web" {
  for_each = var.observability_enabled ? toset(["80", "443"]) : toset([])

  security_group_id = aws_security_group.observability[0].id
  description       = "Signed OS packages, container image pulls, and SSM via NAT"
  ip_protocol       = "tcp"
  from_port         = tonumber(each.key)
  to_port           = tonumber(each.key)
  cidr_ipv4         = "0.0.0.0/0"
}

resource "aws_vpc_security_group_ingress_rule" "observability_otlp" {
  count = var.observability_enabled ? 1 : 0

  security_group_id            = aws_security_group.observability[0].id
  description                  = "OTLP HTTP from application tasks"
  ip_protocol                  = "tcp"
  from_port                    = 4318
  to_port                      = 4318
  referenced_security_group_id = aws_security_group.application.id
}

resource "aws_vpc_security_group_egress_rule" "application_otlp" {
  count = var.observability_enabled ? 1 : 0

  security_group_id            = aws_security_group.application.id
  description                  = "OTLP HTTP to the private observability host"
  ip_protocol                  = "tcp"
  from_port                    = 4318
  to_port                      = 4318
  referenced_security_group_id = aws_security_group.observability[0].id
}

resource "aws_vpc_security_group_egress_rule" "observability_scrape" {
  count = var.observability_enabled ? 1 : 0

  security_group_id            = aws_security_group.observability[0].id
  description                  = "Prometheus scrapes of the ECS API"
  ip_protocol                  = "tcp"
  from_port                    = 8000
  to_port                      = 8000
  referenced_security_group_id = aws_security_group.application.id
}

resource "aws_vpc_security_group_ingress_rule" "application_scrape" {
  count = var.observability_enabled ? 1 : 0

  security_group_id            = aws_security_group.application.id
  description                  = "Metrics scrapes from the private observability host"
  ip_protocol                  = "tcp"
  from_port                    = 8000
  to_port                      = 8000
  referenced_security_group_id = aws_security_group.observability[0].id
}
